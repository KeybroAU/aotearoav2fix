// Draws the fences and railings near the player.
// The map holds every one of them and they stop players, bullets and vehicles, but the game leaves most of the map's own
// wall panels undrawn. These copies exist on the player's own game only, and only within a few hundred metres.
class AotearoaFences
{
	static const string LIST = "maps/aotearoa/data/fences.txt";
	static const int CELL = 100;
	static const int NEAR = 4;		// squares each way that get drawn
	static const int FAR = 5;		// squares further than this are taken down
	static const int AT_ONCE = 60;	// most panels made in one go

	protected ref array<string> m_Models = new array<string>();
	protected ref map<int, ref array<string>> m_Cells = new map<int, ref array<string>>();
	protected ref map<int, ref array<Object>> m_Live = new map<int, ref array<Object>>();

	void AotearoaFences()
	{
		FileHandle f = OpenFile(LIST, FileMode.READ);
		if (f == 0)
		{
			Print("[Aotearoa] fence list not found");
			return;
		}
		string line;
		int count = 0;
		array<string> cell;
		while (FGets(f, line) >= 0)
		{
			if (line.Length() < 3) continue;
			string kind = line.Substring(0, 1);
			string rest = line.Substring(2, line.Length() - 2);
			if (kind == "M")
			{
				rest.Replace("/", "\\");
				m_Models.Insert(rest);
			}
			else if (kind == "C")
			{
				cell = new array<string>();
				m_Cells.Set(rest.ToInt(), cell);
			}
			else if (cell)
			{
				cell.Insert(rest);
				count++;
			}
		}
		CloseFile(f);
		Print("[Aotearoa] fences " + count + " in " + m_Cells.Count() + " squares");
	}

	void ~AotearoaFences()
	{
		if (!GetGame()) return;
		foreach (int key, array<Object> old : m_Live) Remove(old);
	}

	protected void Remove(array<Object> old)
	{
		foreach (Object o : old)
		{
			if (o) GetGame().ObjectDelete(o);
		}
	}

	void Update(vector at)
	{
		int cx = Math.Floor(at[0] / CELL);
		int cz = Math.Floor(at[2] / CELL);
		for (int i = m_Live.Count() - 1; i >= 0; i--)
		{
			int key = m_Live.GetKey(i);
			if (Math.AbsInt(key / 1000 - cx) <= FAR && Math.AbsInt(key % 1000 - cz) <= FAR) continue;
			Remove(m_Live.GetElement(i));
			m_Live.Remove(key);
		}
		int made = 0;
		for (int ring = 0; ring <= NEAR; ring++)	// nearest squares first
		{
			for (int x = cx - ring; x <= cx + ring; x++)
			{
				for (int z = cz - ring; z <= cz + ring; z++)
				{
					if (Math.AbsInt(x - cx) != ring && Math.AbsInt(z - cz) != ring) continue;
					int c = x * 1000 + z;
					if (m_Live.Contains(c) || !m_Cells.Contains(c)) continue;
					made += Draw(c);
					if (made >= AT_ONCE) return;
				}
			}
		}
	}

	protected int Draw(int c)
	{
		array<Object> mine = new array<Object>();
		array<string> q = new array<string>();
		foreach (string line : m_Cells.Get(c))
		{
			q.Clear();
			line.Split(" ", q);
			if (q.Count() < 7) continue;
			vector turn = Vector(q[4].ToFloat(), q[5].ToFloat(), q[6].ToFloat()) * Math.DEG2RAD;	// this call wants radians
			Object o = GetGame().CreateStaticObjectUsingP3D(m_Models[q[0].ToInt()], Vector(q[1].ToFloat(), q[2].ToFloat(), q[3].ToFloat()), turn, 1.0, true);
			if (o) mine.Insert(o);
		}
		m_Live.Set(c, mine);
		return mine.Count();
	}
};

modded class MissionGameplay
{
	protected ref AotearoaFences m_AotearoaFences;
	protected float m_AotearoaFenceTime;

	override void OnUpdate(float timeslice)
	{
		super.OnUpdate(timeslice);
		m_AotearoaFenceTime += timeslice;
		if (m_AotearoaFenceTime < 0.25) return;
		m_AotearoaFenceTime = 0;
		if (!GetGame().GetPlayer()) return;
		if (!m_AotearoaFences)
		{
			string world;
			GetGame().GetWorldName(world);
			world.ToLower();
			if (world != "aotearoa") return;
			m_AotearoaFences = new AotearoaFences();
		}
		m_AotearoaFences.Update(GetGame().GetCurrentCameraPosition());
	}
};
