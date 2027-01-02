"""Furnished rooms: what goes where. Used for the pictures and written out as server/room_sets.json for placing.

Middle of the room at 0, 0, back wall at +y. Each thing: name, x, y, height, turn (degrees, anticlockwise from above; 0 faces -y).
"""
SETS = {
    "lounge": ((4.8, 4.2), [
        ("log_burner", -.15, 1.56, 0, 0), ("bookcase", 1.45, 1.94, 0, 0), ("sofa_floral", 1.84, .30, 0, -90), ("tv_old", -2.12, -.25, 0, 90), ("armchair_floral", -1.55, 1.25, 0, 42),
        ("sheepskin", -.1, .35, 0, 8), ("flying_ducks", -2.39, -.1, 0, 90), ("picture_lake", 2.39, .35, .1, -90), ("antlers", -1.45, 2.09, -.05, 0), ("toy_bee", .55, -.35, 0, 35), ("heater", -2.15, -1.25, 0, 90)]),
    "kitchen": ((4.4, 3.8), [
        ("kitchen_bench", -.95, 1.58, 0, 0), ("stove", .28, 1.55, 0, 0), ("fridge", .97, 1.52, 0, 0), ("kitchen_wall_cupboard", -.25, 1.89, .02, 0), ("formica_table", .25, -.35, 0, 4), ("bench_clutter", .22, -.25, .76, 6),
        ("kitchen_chair", -.15, .38, 0, 8), ("kitchen_chair", .62, .42, 0, -14), ("kitchen_chair", 1.22, -.32, 0, -84), ("kitchen_chair", -.95, -.60, 0, 118), ("wall_clock", -1.45, 1.89, .05, 0),
        ("wall_calendar", 2.19, .55, 0, -90), ("picture_paddock", -2.19, .2, .1, 90), ("sideboard", -1.95, -.45, 0, 90)]),
    "bedroom": ((4.4, 4.0), [
        ("double_bed", -.1, .93, 0, 0), ("wardrobe", -1.85, .95, 0, 90), ("drawers", 1.25, 1.74, 0, 0), ("picture_coast", -.1, 1.99, .2, 0), ("sheepskin", 1.25, .1, 0, 78), ("heater", 1.95, .85, 0, -70)]),
    "bathroom and laundry": ((4.6, 3.4), [
        ("bath", -1.42, 1.30, 0, 0), ("vanity", -.05, 1.44, 0, 0), ("toilet", .78, 1.30, 0, 0), ("water_cylinder", 1.85, 1.35, 0, 0), ("washing_machine", 1.98, .45, 0, -90), ("laundry_tub", 2.0, -.55, 0, -90), ("braided_rug", -.7, .1, 0, 0)]),
    "back porch": ((4.2, 3.6), [
        ("bunk_bed", -1.45, .65, 0, 0), ("coat_hooks", .1, 1.79, 0, 0), ("gumboots", .1, 1.45, 0, 0), ("dart_board", 1.35, 1.79, 0, 0), ("armchair_floral", 1.35, .25, 0, -62), ("braided_rug", .15, .1, 0, 90)]),
}
