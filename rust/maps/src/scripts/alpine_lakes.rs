//! Alpine Lakes: High Alpine mountains surrounding deep valleys strung with mountain streams and finger-like lakes.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let is_late_spring_biome = map.settings.biome == "alpine/late_spring";
    map.set_fog_thickness(if is_late_spring_biome { 0.26 } else { 0.19 });
    map.set_fog_factor(if is_late_spring_biome { 0.4 } else { 0.35 });
    map.set_effect("hdr");
    map.set_saturation(if is_late_spring_biome { 0.48 } else { 0.37 });
    if is_late_spring_biome {
        map.set_contrast(0.53);
        map.set_bloom(0.12);
    }

    let forest = mix![grown(biome.terrain("forestFloor"), biome.tree1), biome.terrain("forestFloor")];
    let height_sea_ground = -5.0;
    let height_land = 3.0;
    map.start(height_land, biome.main_terrain);
    let player_count = map.player_count();
    let player = map.new_class();
    let hill = map.new_class();
    let forest_class = map.new_class();
    let water = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());

    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(biome.road_wild, biome.road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            trees: Some(Trees::new(biome.tree1, map.scale(3, 12))),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(20);

    map.create_mountains_like(
        &Mountain {
            height: map.scale(40, 60).floor(),
            min_radius: map.scale(4, 5).floor(),
            max_radius: map.scale(7, 15).floor(),
            circles: map.scale(5, 15).floor(),
            ..Mountain::usual(map, biome.cliff, hill)
        },
        avoid![player, 20, hill, 8],
        map.scale(10, 40) * player_count as f64,
    );

    map.progress(30);
    map.log("Creating lakes");
    map.create_areas(
        chain(1, map.scale(4, 8).floor(), map.scale(40, 180).floor(), 0.7),
        (
            layered(terrains![biome.shore, biome.water], &[1.0]),
            level(height_sea_ground, 5),
            mark(water),
        ),
        avoid![player, 20, water, 8],
        (map.scale(5, 16), 1),
    );

    map.cover_heights(3, map.scale(20, 40).floor(), Limits::Neither, biome.cliff);
    map.cover_heights(map.scale(20, 40).floor(), 100, Limits::Both, biome.terrain("snowLimited"));
    map.create_bumps(avoid![water, 2, player, 20]);
    let (forest_trees, straggler_trees) = map.tree_counts(500, 3000, 0.7);
    map.create_forests(
        Forest::new(
            biome.main_terrain,
            biome.terrain("forestFloor"),
            biome.terrain("forestFloor"),
            forest,
            forest,
        ),
        avoid![player, 20, forest_class, 17, hill, 0, water, 2],
        forest_class,
        forest_trees,
    );

    map.progress(60);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![
            mix![biome.dirt, biome.terrain("halfSnow")],
            mix![biome.terrain("halfSnow"), biome.terrain("snowLimited")]
        ],
        &[2.0],
        avoid![water, 3, forest_class, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );

    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        biome.tier2_terrain,
        avoid![water, 3, forest_class, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );
    map.progress(65);
    map.log("Creating stone mines");
    map.create_mines(
        [
            vec![
                item(biome.stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(biome.stone_small, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(biome.stone_small, 2, 5, 1, 3)],
        ],
        avoid![water, 3, forest_class, 1, player, 20, rock, 10, hill, 1],
        rock,
    );

    map.log("Creating metal mines");
    map.create_mines(
        [vec![item(biome.metal_large, 1, 1, 0, 4)]],
        avoid![water, 3, forest_class, 1, player, 20, metal, 10, rock, 5, hill, 1],
        metal,
    );

    map.progress(70);

    map.create_decoration(
        [
            (vec![item(biome.rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (
                vec![item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)],
                map.scale_area(8),
            ),
            (vec![item(biome.grass_short, 1, 2, 0, 1)], map.scale_area(13)),
            (
                vec![item(biome.grass, 2, 4, 0, 1.8), item(biome.grass_short, 3, 6, 1.2, 2.5)],
                map.scale_area(13),
            ),
            (
                vec![item(biome.bush_medium, 1, 2, 0, 2), item(biome.bush_small, 2, 4, 0, 2)],
                map.scale_area(13),
            ),
        ],
        avoid![water, 0, forest_class, 0, player, 0, hill, 0],
    );

    map.progress(75);

    map.create_food(
        [
            (vec![item(biome.main_huntable_animal, 5, 7, 0, 4)], 3 * player_count),
            (vec![item(biome.secondary_huntable_animal, 2, 3, 0, 2)], 3 * player_count),
        ],
        avoid![water, 3, forest_class, 0, player, 20, hill, 1, food, 20],
        food,
    );

    map.create_food(
        [(
            vec![item(biome.fruit_bush, 5, 7, 0, 4)],
            map.random.whole(1, 4) * player_count as f64 + 2.0,
        )],
        avoid![water, 3, forest_class, 0, player, 20, hill, 1, food, 10],
        food,
    );

    map.create_food(
        [(vec![item(biome.fish, 2, 3, 0, 2)], 20 * player_count)],
        avoid![food, 8] & stay![water, 2],
        food,
    );

    map.progress(85);

    map.create_straggler_trees(
        &[biome.tree1],
        avoid![water, 5, forest_class, 3, hill, 1, player, 12, metal, 6, rock, 6],
        forest_class,
        straggler_trees,
    );

    map.place_nomads(player, avoid![water, 4, forest_class, 1, metal, 4, rock, 4, hill, 4, food, 2]);
    map.set_sky(map.random.pick(&["cirrus", "cumulus", "sunny"]));
    map.set_sun_rotation(map.random.angle());
    map.set_sun_elevation(PI * map.random.float(1.0 / 5.0, 1.0 / 3.0));
    // dark majestic blue
    map.set_water_color(0, 0.047, 0.286);
    // light blue
    map.set_water_tint(0.471, 0.776, 0.863);
    map.set_water_murkiness(0.82);
    map.set_water_waviness(3);
    map.set_water_type("clap");
}
