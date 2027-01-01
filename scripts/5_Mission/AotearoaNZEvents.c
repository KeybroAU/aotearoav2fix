// New Zealand map events: milk tanker and logging truck crashes, endless road works, a booze bus and so on.
// The server keeps a few of each going. Once one is old and nobody is near, it is cleared and another starts elsewhere.
// Sites and loot come from aotearoa/nz_events.json in the mission (tools/nz_events.py). No file, no events.
class AotearoaNZObject
{
	string cls;
	float x;
	float z;
	float yaw;
	int lean;		// 1 = tip it along the slope, for vehicles
}

class AotearoaNZLoot
{
	int minItems;
	int maxItems;
	ref array<string> items;
}

class AotearoaNZSite
{
	string name;
	float x;
	float z;
	ref array<ref AotearoaNZObject> objects;
	ref array<float> spots;		// x, z, x, z: open ground where loot may lie
}

class AotearoaNZKind
{
	string kind;
	string label;
	int active;			// how many run at once, 0 turns the kind off
	int minutes;		// how long one stays before it may move
	float clearRadius;	// no trees, rocks or buildings this close to the middle; 0 on roads
	int minInfected;
	int maxInfected;
	ref array<string> infected;
	int minAnimals;
	int maxAnimals;
	ref array<string> animals;
	ref array<ref AotearoaNZLoot> loot;
	ref array<ref AotearoaNZSite> sites;
}

class AotearoaNZFile
{
	ref array<ref AotearoaNZKind> kinds;
}

class AotearoaNZLive
{
	AotearoaNZKind m_Kind;
	AotearoaNZSite m_Site;
	float m_EndTime;
	bool m_Woken;		// the infected and animals wait until a player comes close
	ref array<Object> m_Wrecks = new array<Object>();
	ref array<EntityAI> m_Loot = new array<EntityAI>();
	ref array<Object> m_Alive = new array<Object>();
}

class AotearoaNZEvents
{
	static const string LIST = "$mission:aotearoa/nz_events.json";
	static const int TICK = 10;				// seconds; at most one event starts each time
	static const float WAKE = 350;			// a player this close brings out the infected and animals
	static const float KEEP_AWAY = 500;		// nothing starts or is cleared with a player this close
	static const float APART = 400;			// nor with another of these events this close
	static const float BASE_GAP = 60;		// nor this close to a car, tent, stash or something a player built
	static const float LOOT_RADIUS = 40;	// loot carried further than this is left alone when the site is cleared

	protected ref AotearoaNZFile m_File;
	protected ref array<ref AotearoaNZLive> m_Live = new array<ref AotearoaNZLive>();
	protected int m_Next;

	void AotearoaNZEvents()
	{
		if (!FileExist(LIST)) return;
		JsonFileLoader<AotearoaNZFile>.JsonLoadFile(LIST, m_File);
		if (!m_File || !m_File.kinds || m_File.kinds.Count() == 0)
		{
			Print("[Aotearoa] nz_events.json could not be read");
			return;
		}
		foreach (AotearoaNZKind k : m_File.kinds)
		{
			DropUnknown(k.infected);
			DropUnknown(k.animals);
			if (!k.loot) continue;
			foreach (AotearoaNZLoot l : k.loot) DropUnknown(l.items);
		}
		Print("[Aotearoa] NZ events: " + m_File.kinds.Count().ToString() + " kinds");
		GetGame().GetCallQueue(CALL_CATEGORY_GAMEPLAY).CallLater(Tick, TICK * 1000, true);
	}

	void ~AotearoaNZEvents()
	{
		if (GetGame()) GetGame().GetCallQueue(CALL_CATEGORY_GAMEPLAY).Remove(Tick);
	}

	// Items from mods this server doesn't run are left out, so the list can name Kiwi Kai and Kiwi QOL things.
	protected void DropUnknown(array<string> names)
	{
		if (!names) return;
		for (int i = names.Count() - 1; i >= 0; i--)
		{
			string n = names[i];
			if (GetGame().ConfigIsExisting("CfgVehicles " + n)) continue;
			if (GetGame().ConfigIsExisting("CfgWeapons " + n)) continue;
			if (GetGame().ConfigIsExisting("CfgMagazines " + n)) continue;
			names.RemoveOrdered(i);
		}
	}

	protected float Nearest(array<Man> players, float x, float z)
	{
		float best = 1000000;
		foreach (Man p : players)
		{
			if (!p) continue;
			vector at = p.GetPosition();
			float dx = at[0] - x;
			float dz = at[2] - z;
			float d = Math.Sqrt(dx * dx + dz * dz);
			if (d < best) best = d;
		}
		return best;
	}

	void Tick()
	{
		array<Man> players = new array<Man>();
		GetGame().GetPlayers(players);
		float now = GetGame().GetTickTime();
		for (int i = m_Live.Count() - 1; i >= 0; i--)
		{
			AotearoaNZLive e = m_Live[i];
			float d = Nearest(players, e.m_Site.x, e.m_Site.z);
			if (!e.m_Woken && d < WAKE) Wake(e);
			if (now > e.m_EndTime && d > KEEP_AWAY)
			{
				Clear(e);
				m_Live.RemoveOrdered(i);
			}
		}
		// Take the kinds in turn, one start a tick, so the server never builds them all at once.
		int count = m_File.kinds.Count();
		for (int n = 0; n < count; n++)
		{
			AotearoaNZKind k = m_File.kinds[(m_Next + n) % count];
			if (!k.sites || Running(k) >= Math.Min(k.active, k.sites.Count())) continue;
			m_Next = (m_Next + n + 1) % count;
			TryStart(k, players, now);
			return;
		}
	}

	protected int Running(AotearoaNZKind k)
	{
		int c = 0;
		foreach (AotearoaNZLive e : m_Live)
		{
			if (e.m_Kind == k) c++;
		}
		return c;
	}

	protected bool InUse(AotearoaNZSite s)
	{
		foreach (AotearoaNZLive e : m_Live)
		{
			float dx = e.m_Site.x - s.x;
			float dz = e.m_Site.z - s.z;
			if (dx * dx + dz * dz < APART * APART) return true;
		}
		return false;
	}

	protected void TryStart(AotearoaNZKind k, array<Man> players, float now)
	{
		for (int go = 0; go < 6; go++)
		{
			AotearoaNZSite s = k.sites[Math.RandomInt(0, k.sites.Count())];
			if (InUse(s)) continue;
			if (Nearest(players, s.x, s.z) < KEEP_AWAY) continue;
			if (Blocked(s, k.clearRadius)) continue;
			Start(k, s, now);
			return;
		}
	}

	protected bool Blocked(AotearoaNZSite s, float r)
	{
		vector middle = Vector(s.x, GetGame().SurfaceY(s.x, s.z), s.z);
		array<Object> found = new array<Object>();
		GetGame().GetObjectsAtPosition(middle, BASE_GAP, found, null);
		vector box[2];
		foreach (Object o : found)
		{
			if (!o) continue;
			if (o.IsTransport() || o.IsInherited(BaseBuildingBase) || o.IsInherited(TentBase) || o.IsInherited(DeployableContainer_Base)) return true;
			if (r <= 0 || vector.Distance(o.GetPosition(), middle) > r) continue;
			if (o.IsMan() || o.IsDayZCreature() || o.IsItemBase()) continue;
			if (o.IsTree() || o.IsRock() || o.IsBuilding()) return true;
			if (o.GetCollisionBox(box) && box[1][1] - box[0][1] > 1.2) return true;
		}
		return false;
	}

	protected void Start(AotearoaNZKind k, AotearoaNZSite s, float now)
	{
		AotearoaNZLive e = new AotearoaNZLive();
		e.m_Kind = k;
		e.m_Site = s;
		e.m_EndTime = now + k.minutes * 60 * Math.RandomFloat(0.75, 1.25);
		if (s.objects)
		{
			foreach (AotearoaNZObject o : s.objects)
			{
				Object made = Place(o);
				if (made) e.m_Wrecks.Insert(made);
				else Print("[Aotearoa] NZ event object missing: " + o.cls);
			}
		}
		array<int> order = new array<int>();
		if (s.spots)
		{
			for (int i = 0; i < s.spots.Count() / 2; i++) order.Insert(i);
		}
		for (int j = order.Count() - 1; j > 0; j--) order.SwapItems(j, Math.RandomInt(0, j + 1));
		if (k.loot)
		{
			foreach (AotearoaNZLoot l : k.loot)
			{
				if (!l.items || l.items.Count() == 0) continue;
				int want = Math.RandomIntInclusive(l.minItems, l.maxItems);
				for (int n = 0; n < want && order.Count() > 0; n++)
				{
					int at = order[order.Count() - 1];
					order.RemoveOrdered(order.Count() - 1);
					float px = s.spots[at * 2];
					float pz = s.spots[at * 2 + 1];
					EntityAI item = EntityAI.Cast(GetGame().CreateObjectEx(l.items.GetRandomElement(), Vector(px, GetGame().SurfaceY(px, pz), pz), ECE_PLACE_ON_SURFACE));
					if (!item) continue;
					item.SetHealth01("", "", Math.RandomFloat(0.35, 0.95));
					e.m_Loot.Insert(item);
				}
			}
		}
		m_Live.Insert(e);
		Print("[Aotearoa] NZ event: " + s.name + " at " + s.x.ToString() + " " + s.z.ToString());
	}

	protected Object Place(AotearoaNZObject o)
	{
		float y = GetGame().SurfaceY(o.x, o.z);
		int flags = ECE_SETUP | ECE_UPDATEPATHGRAPH | ECE_CREATEPHYSICS | ECE_NOLIFETIME | ECE_DYNAMIC_PERSISTENCY;
		Object made = GetGame().CreateObjectEx(o.cls, Vector(o.x, y, o.z), flags, RF_IGNORE);
		if (!made) return null;
		// Most DayZ wrecks have their origin in the middle of the model, so lift them onto their wheels.
		vector middle = made.GetBoundingCenter();
		made.SetPosition(Vector(o.x, y + middle[1], o.z));
		vector turn = Vector(o.yaw, 0, 0);
		if (o.lean == 1)
		{
			float sx = Math.Sin(o.yaw * Math.DEG2RAD) * 2.5;
			float sz = Math.Cos(o.yaw * Math.DEG2RAD) * 2.5;
			float rise = GetGame().SurfaceY(o.x + sx, o.z + sz) - GetGame().SurfaceY(o.x - sx, o.z - sz);
			vector dir = Vector(sx * 2, rise, sz * 2);
			turn = dir.VectorToAngles();
		}
		made.SetOrientation(turn);
		made.Update();
		return made;
	}

	protected void Wake(AotearoaNZLive e)
	{
		e.m_Woken = true;
		Spread(e, e.m_Kind.infected, e.m_Kind.minInfected, e.m_Kind.maxInfected, 9, 20);
		Spread(e, e.m_Kind.animals, e.m_Kind.minAnimals, e.m_Kind.maxAnimals, 14, 35);
	}

	protected void Spread(AotearoaNZLive e, array<string> names, int least, int most, float from, float to)
	{
		if (!names || names.Count() == 0 || most <= 0) return;
		int want = Math.RandomIntInclusive(least, most);
		for (int i = 0; i < want; i++)
		{
			float a = Math.RandomFloat(0, Math.PI2);
			float d = Math.RandomFloat(from, to);
			float px = e.m_Site.x + Math.Cos(a) * d;
			float pz = e.m_Site.z + Math.Sin(a) * d;
			if (GetGame().SurfaceIsSea(px, pz) || GetGame().SurfaceIsPond(px, pz)) continue;
			Object made = GetGame().CreateObjectEx(names.GetRandomElement(), Vector(px, GetGame().SurfaceY(px, pz), pz), ECE_PLACE_ON_SURFACE | ECE_INITAI);
			if (made) e.m_Alive.Insert(made);
		}
	}

	protected void Clear(AotearoaNZLive e)
	{
		foreach (Object w : e.m_Wrecks)
		{
			if (w) GetGame().ObjectDelete(w);
		}
		foreach (Object z : e.m_Alive)
		{
			if (z) GetGame().ObjectDelete(z);
		}
		foreach (EntityAI item : e.m_Loot)
		{
			if (!item || item.GetHierarchyParent()) continue;
			vector at = item.GetPosition();
			float dx = at[0] - e.m_Site.x;
			float dz = at[2] - e.m_Site.z;
			if (dx * dx + dz * dz < LOOT_RADIUS * LOOT_RADIUS) GetGame().ObjectDelete(item);
		}
		Print("[Aotearoa] NZ event over: " + e.m_Site.name);
	}
}

modded class MissionServer
{
	protected ref AotearoaNZEvents m_AotearoaNZEvents;

	override void OnInit()
	{
		super.OnInit();
		string world;
		GetGame().GetWorldName(world);
		world.ToLower();
		if (world == "aotearoa") m_AotearoaNZEvents = new AotearoaNZEvents();
	}
}
