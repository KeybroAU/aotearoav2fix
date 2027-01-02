// Written by tools/mod.py. Change the props there, not here.
class CfgPatches
{
	class KeybroNZProps
	{
		units[] =
		{
			"Land_nz_prop_antlers",
			"Land_nz_prop_armchair_floral",
			"Land_nz_prop_bath",
			"Land_nz_prop_beehives",
			"Land_nz_prop_bench_clutter",
			"Land_nz_prop_bookcase",
			"Land_nz_prop_braided_rug",
			"Land_nz_prop_bunk_bed",
			"Land_nz_prop_cattle_stop",
			"Land_nz_prop_clothesline",
			"Land_nz_prop_coat_hooks",
			"Land_nz_prop_dart_board",
			"Land_nz_prop_double_bed",
			"Land_nz_prop_drawers",
			"Land_nz_prop_farm_gate",
			"Land_nz_prop_fence_strainer",
			"Land_nz_prop_fence_wire",
			"Land_nz_prop_flying_ducks",
			"Land_nz_prop_formica_table",
			"Land_nz_prop_fridge",
			"Land_nz_prop_gumboots",
			"Land_nz_prop_heater",
			"Land_nz_prop_honesty_stall",
			"Land_nz_prop_kayak_rack",
			"Land_nz_prop_kitchen_bench",
			"Land_nz_prop_kitchen_chair",
			"Land_nz_prop_kitchen_wall_cupboard",
			"Land_nz_prop_laundry_tub",
			"Land_nz_prop_letterbox_can",
			"Land_nz_prop_letterbox_microwave",
			"Land_nz_prop_letterbox_row",
			"Land_nz_prop_log_burner",
			"Land_nz_prop_long_drop",
			"Land_nz_prop_picnic_table",
			"Land_nz_prop_picture_coast",
			"Land_nz_prop_picture_lake",
			"Land_nz_prop_picture_paddock",
			"Land_nz_prop_sheep_ramp",
			"Land_nz_prop_sheep_yard",
			"Land_nz_prop_sheepskin",
			"Land_nz_prop_sideboard",
			"Land_nz_prop_sign_aa",
			"Land_nz_prop_sign_doc",
			"Land_nz_prop_sign_kiwi",
			"Land_nz_prop_sign_onelane",
			"Land_nz_prop_silage_bales",
			"Land_nz_prop_sofa_floral",
			"Land_nz_prop_stove",
			"Land_nz_prop_tin_boat",
			"Land_nz_prop_toilet",
			"Land_nz_prop_toy_bee",
			"Land_nz_prop_trampoline",
			"Land_nz_prop_trough",
			"Land_nz_prop_tv_old",
			"Land_nz_prop_vanity",
			"Land_nz_prop_wall_calendar",
			"Land_nz_prop_wall_clock",
			"Land_nz_prop_wardrobe",
			"Land_nz_prop_washing_machine",
			"Land_nz_prop_water_cylinder",
			"Land_nz_prop_water_tank",
			"Land_nz_prop_woodpile"
		};
		weapons[] = {};
		requiredVersion = 0.1;
		requiredAddons[] = {"DZ_Data", "DZ_Structures", "KeybrosCore"};
	};
};

class CfgMods
{
	class KeybroNZProps
	{
		dir = "KeybroNZProps";
		name = "Keybro NZ Props";
		author = "KeybroAU";
		version = "0.1";
		type = "mod";
	};
};

class CfgVehicles
{
	class HouseNoDestruct;
	class Land_nz_prop_antlers: HouseNoDestruct
	{
		scope = 1;
		displayName = "Mounted deer antlers";
		model = "\KeybroNZProps\data\nz_prop_antlers.p3d";
	};
	class Land_nz_prop_armchair_floral: HouseNoDestruct
	{
		scope = 1;
		displayName = "Floral armchair";
		model = "\KeybroNZProps\data\nz_prop_armchair_floral.p3d";
	};
	class Land_nz_prop_bath: HouseNoDestruct
	{
		scope = 1;
		displayName = "Avocado bath";
		model = "\KeybroNZProps\data\nz_prop_bath.p3d";
	};
	class Land_nz_prop_beehives: HouseNoDestruct
	{
		scope = 1;
		displayName = "Manuka honey hives";
		model = "\KeybroNZProps\data\nz_prop_beehives.p3d";
	};
	class Land_nz_prop_bench_clutter: HouseNoDestruct
	{
		scope = 1;
		displayName = "Kitchen bench bits";
		model = "\KeybroNZProps\data\nz_prop_bench_clutter.p3d";
	};
	class Land_nz_prop_bookcase: HouseNoDestruct
	{
		scope = 1;
		displayName = "Bookcase";
		model = "\KeybroNZProps\data\nz_prop_bookcase.p3d";
	};
	class Land_nz_prop_braided_rug: HouseNoDestruct
	{
		scope = 1;
		displayName = "Braided rag rug";
		model = "\KeybroNZProps\data\nz_prop_braided_rug.p3d";
	};
	class Land_nz_prop_bunk_bed: HouseNoDestruct
	{
		scope = 1;
		displayName = "Hut bunks";
		model = "\KeybroNZProps\data\nz_prop_bunk_bed.p3d";
	};
	class Land_nz_prop_cattle_stop: HouseNoDestruct
	{
		scope = 1;
		displayName = "Cattle stop";
		model = "\KeybroNZProps\data\nz_prop_cattle_stop.p3d";
	};
	class Land_nz_prop_clothesline: HouseNoDestruct
	{
		scope = 1;
		displayName = "Rotary clothesline";
		model = "\KeybroNZProps\data\nz_prop_clothesline.p3d";
	};
	class Land_nz_prop_coat_hooks: HouseNoDestruct
	{
		scope = 1;
		displayName = "Coat hooks with a bush shirt and raincoat";
		model = "\KeybroNZProps\data\nz_prop_coat_hooks.p3d";
	};
	class Land_nz_prop_dart_board: HouseNoDestruct
	{
		scope = 1;
		displayName = "Dartboard";
		model = "\KeybroNZProps\data\nz_prop_dart_board.p3d";
	};
	class Land_nz_prop_double_bed: HouseNoDestruct
	{
		scope = 1;
		displayName = "Double bed with crochet blanket";
		model = "\KeybroNZProps\data\nz_prop_double_bed.p3d";
	};
	class Land_nz_prop_drawers: HouseNoDestruct
	{
		scope = 1;
		displayName = "Chest of drawers";
		model = "\KeybroNZProps\data\nz_prop_drawers.p3d";
	};
	class Land_nz_prop_farm_gate: HouseNoDestruct
	{
		scope = 1;
		displayName = "Steel farm gate, 3.6 m";
		model = "\KeybroNZProps\data\nz_prop_farm_gate.p3d";
		class Doors
		{
			class Doors1
			{
				displayName = "the gate";
				component = "Doors1";
				soundPos = "doors1_action";
				animPeriod = 1.2;
				initPhase = 0;
				initOpened = 0.4;
				soundOpen = "doorMetalSmallOpen";
				soundClose = "doorMetalSmallClose";
				soundLocked = "doorMetalSmallRattle";
				soundOpenABit = "doorMetalSmallOpenABit";
			};
		};
	};
	class Land_nz_prop_fence_strainer: HouseNoDestruct
	{
		scope = 1;
		displayName = "Strainer post with stay";
		model = "\KeybroNZProps\data\nz_prop_fence_strainer.p3d";
	};
	class Land_nz_prop_fence_wire: HouseNoDestruct
	{
		scope = 1;
		displayName = "Number 8 wire fence, 5 m";
		model = "\KeybroNZProps\data\nz_prop_fence_wire.p3d";
	};
	class Land_nz_prop_flying_ducks: HouseNoDestruct
	{
		scope = 1;
		displayName = "Three flying ducks";
		model = "\KeybroNZProps\data\nz_prop_flying_ducks.p3d";
	};
	class Land_nz_prop_formica_table: HouseNoDestruct
	{
		scope = 1;
		displayName = "Formica kitchen table";
		model = "\KeybroNZProps\data\nz_prop_formica_table.p3d";
	};
	class Land_nz_prop_fridge: HouseNoDestruct
	{
		scope = 1;
		displayName = "Old round-shouldered fridge";
		model = "\KeybroNZProps\data\nz_prop_fridge.p3d";
	};
	class Land_nz_prop_gumboots: HouseNoDestruct
	{
		scope = 1;
		displayName = "Gumboots and jandals on a mat";
		model = "\KeybroNZProps\data\nz_prop_gumboots.p3d";
	};
	class Land_nz_prop_heater: HouseNoDestruct
	{
		scope = 1;
		displayName = "Two-bar heater";
		model = "\KeybroNZProps\data\nz_prop_heater.p3d";
	};
	class Land_nz_prop_honesty_stall: HouseNoDestruct
	{
		scope = 1;
		displayName = "Roadside honesty stall";
		model = "\KeybroNZProps\data\nz_prop_honesty_stall.p3d";
	};
	class Land_nz_prop_kayak_rack: HouseNoDestruct
	{
		scope = 1;
		displayName = "Kayak rack";
		model = "\KeybroNZProps\data\nz_prop_kayak_rack.p3d";
	};
	class Land_nz_prop_kitchen_bench: HouseNoDestruct
	{
		scope = 1;
		displayName = "Kitchen bench with sink, 1.8 m";
		model = "\KeybroNZProps\data\nz_prop_kitchen_bench.p3d";
	};
	class Land_nz_prop_kitchen_chair: HouseNoDestruct
	{
		scope = 1;
		displayName = "Chrome and vinyl kitchen chair";
		model = "\KeybroNZProps\data\nz_prop_kitchen_chair.p3d";
	};
	class Land_nz_prop_kitchen_wall_cupboard: HouseNoDestruct
	{
		scope = 1;
		displayName = "Kitchen wall cupboards, 1.2 m";
		model = "\KeybroNZProps\data\nz_prop_kitchen_wall_cupboard.p3d";
	};
	class Land_nz_prop_laundry_tub: HouseNoDestruct
	{
		scope = 1;
		displayName = "Double concrete laundry tub";
		model = "\KeybroNZProps\data\nz_prop_laundry_tub.p3d";
	};
	class Land_nz_prop_letterbox_can: HouseNoDestruct
	{
		scope = 1;
		displayName = "Milk can letterbox";
		model = "\KeybroNZProps\data\nz_prop_letterbox_can.p3d";
	};
	class Land_nz_prop_letterbox_microwave: HouseNoDestruct
	{
		scope = 1;
		displayName = "Microwave letterbox";
		model = "\KeybroNZProps\data\nz_prop_letterbox_microwave.p3d";
	};
	class Land_nz_prop_letterbox_row: HouseNoDestruct
	{
		scope = 1;
		displayName = "Row of rural letterboxes";
		model = "\KeybroNZProps\data\nz_prop_letterbox_row.p3d";
	};
	class Land_nz_prop_log_burner: HouseNoDestruct
	{
		scope = 1;
		displayName = "Log burner on a hearth";
		model = "\KeybroNZProps\data\nz_prop_log_burner.p3d";
	};
	class Land_nz_prop_long_drop: HouseNoDestruct
	{
		scope = 1;
		displayName = "Long drop toilet";
		model = "\KeybroNZProps\data\nz_prop_long_drop.p3d";
		class Doors
		{
			class Doors1
			{
				displayName = "the dunny";
				component = "Doors1";
				soundPos = "doors1_action";
				animPeriod = 1.2;
				initPhase = 0;
				initOpened = 0.4;
				soundOpen = "doorWoodSmallOpen";
				soundClose = "doorWoodSmallClose";
				soundLocked = "doorWoodSmallRattle";
				soundOpenABit = "doorWoodSmallOpenABit";
			};
		};
	};
	class Land_nz_prop_picnic_table: HouseNoDestruct
	{
		scope = 1;
		displayName = "Campsite picnic table";
		model = "\KeybroNZProps\data\nz_prop_picnic_table.p3d";
	};
	class Land_nz_prop_picture_coast: HouseNoDestruct
	{
		scope = 1;
		displayName = "Painting: pohutukawa coast";
		model = "\KeybroNZProps\data\nz_prop_picture_coast.p3d";
	};
	class Land_nz_prop_picture_lake: HouseNoDestruct
	{
		scope = 1;
		displayName = "Painting: lake and lupins";
		model = "\KeybroNZProps\data\nz_prop_picture_lake.p3d";
	};
	class Land_nz_prop_picture_paddock: HouseNoDestruct
	{
		scope = 1;
		displayName = "Painting: sheep paddock";
		model = "\KeybroNZProps\data\nz_prop_picture_paddock.p3d";
	};
	class Land_nz_prop_sheep_ramp: HouseNoDestruct
	{
		scope = 1;
		displayName = "Sheep loading ramp";
		model = "\KeybroNZProps\data\nz_prop_sheep_ramp.p3d";
	};
	class Land_nz_prop_sheep_yard: HouseNoDestruct
	{
		scope = 1;
		displayName = "Sheep yard rails, 3 m";
		model = "\KeybroNZProps\data\nz_prop_sheep_yard.p3d";
	};
	class Land_nz_prop_sheepskin: HouseNoDestruct
	{
		scope = 1;
		displayName = "Sheepskin rug";
		model = "\KeybroNZProps\data\nz_prop_sheepskin.p3d";
	};
	class Land_nz_prop_sideboard: HouseNoDestruct
	{
		scope = 1;
		displayName = "Sideboard with record player";
		model = "\KeybroNZProps\data\nz_prop_sideboard.p3d";
	};
	class Land_nz_prop_sign_aa: HouseNoDestruct
	{
		scope = 1;
		displayName = "Yellow finger signpost";
		model = "\KeybroNZProps\data\nz_prop_sign_aa.p3d";
	};
	class Land_nz_prop_sign_doc: HouseNoDestruct
	{
		scope = 1;
		displayName = "Green track sign";
		model = "\KeybroNZProps\data\nz_prop_sign_doc.p3d";
	};
	class Land_nz_prop_sign_kiwi: HouseNoDestruct
	{
		scope = 1;
		displayName = "Kiwi crossing sign";
		model = "\KeybroNZProps\data\nz_prop_sign_kiwi.p3d";
	};
	class Land_nz_prop_sign_onelane: HouseNoDestruct
	{
		scope = 1;
		displayName = "One lane bridge sign";
		model = "\KeybroNZProps\data\nz_prop_sign_onelane.p3d";
	};
	class Land_nz_prop_silage_bales: HouseNoDestruct
	{
		scope = 1;
		displayName = "Wrapped silage bales";
		model = "\KeybroNZProps\data\nz_prop_silage_bales.p3d";
	};
	class Land_nz_prop_sofa_floral: HouseNoDestruct
	{
		scope = 1;
		displayName = "Floral sofa";
		model = "\KeybroNZProps\data\nz_prop_sofa_floral.p3d";
	};
	class Land_nz_prop_stove: HouseNoDestruct
	{
		scope = 1;
		displayName = "Old electric stove";
		model = "\KeybroNZProps\data\nz_prop_stove.p3d";
	};
	class Land_nz_prop_tin_boat: HouseNoDestruct
	{
		scope = 1;
		displayName = "Tinny on a trailer";
		model = "\KeybroNZProps\data\nz_prop_tin_boat.p3d";
	};
	class Land_nz_prop_toilet: HouseNoDestruct
	{
		scope = 1;
		displayName = "Toilet";
		model = "\KeybroNZProps\data\nz_prop_toilet.p3d";
	};
	class Land_nz_prop_toy_bee: HouseNoDestruct
	{
		scope = 1;
		displayName = "Wooden pull-along bee";
		model = "\KeybroNZProps\data\nz_prop_toy_bee.p3d";
	};
	class Land_nz_prop_trampoline: HouseNoDestruct
	{
		scope = 1;
		displayName = "Trampoline";
		model = "\KeybroNZProps\data\nz_prop_trampoline.p3d";
	};
	class Land_nz_prop_trough: HouseNoDestruct
	{
		scope = 1;
		displayName = "Concrete water trough";
		model = "\KeybroNZProps\data\nz_prop_trough.p3d";
	};
	class Land_nz_prop_tv_old: HouseNoDestruct
	{
		scope = 1;
		displayName = "Old television on a stand";
		model = "\KeybroNZProps\data\nz_prop_tv_old.p3d";
	};
	class Land_nz_prop_vanity: HouseNoDestruct
	{
		scope = 1;
		displayName = "Bathroom vanity and mirror cabinet";
		model = "\KeybroNZProps\data\nz_prop_vanity.p3d";
	};
	class Land_nz_prop_wall_calendar: HouseNoDestruct
	{
		scope = 1;
		displayName = "Farm supplies calendar";
		model = "\KeybroNZProps\data\nz_prop_wall_calendar.p3d";
	};
	class Land_nz_prop_wall_clock: HouseNoDestruct
	{
		scope = 1;
		displayName = "Kitchen clock";
		model = "\KeybroNZProps\data\nz_prop_wall_clock.p3d";
	};
	class Land_nz_prop_wardrobe: HouseNoDestruct
	{
		scope = 1;
		displayName = "Wardrobe";
		model = "\KeybroNZProps\data\nz_prop_wardrobe.p3d";
	};
	class Land_nz_prop_washing_machine: HouseNoDestruct
	{
		scope = 1;
		displayName = "Top-loading washing machine";
		model = "\KeybroNZProps\data\nz_prop_washing_machine.p3d";
	};
	class Land_nz_prop_water_cylinder: HouseNoDestruct
	{
		scope = 1;
		displayName = "Copper hot water cylinder";
		model = "\KeybroNZProps\data\nz_prop_water_cylinder.p3d";
	};
	class Land_nz_prop_water_tank: HouseNoDestruct
	{
		scope = 1;
		displayName = "Farm water tank";
		model = "\KeybroNZProps\data\nz_prop_water_tank.p3d";
	};
	class Land_nz_prop_woodpile: HouseNoDestruct
	{
		scope = 1;
		displayName = "Stacked firewood";
		model = "\KeybroNZProps\data\nz_prop_woodpile.p3d";
	};
};
