//! Neareastern Badlands: A jumbled maze of cliffs, canyons, and rugged terrain with an oasis in the center Cappadocia is a historical
//! region in Central Anatolia.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let forest_floor = "desert_forestfloor_palms";
    let berry_bush = "gaia/fruit/grapes";
    let camel = "gaia/fauna_camel";
    let gazelle = "gaia/fauna_gazelle";
    let giraffe = "gaia/fauna_giraffe";
    let goat = "gaia/fauna_goat";
    let wildebeest = "gaia/fauna_wildebeest";
    let oasis_tree = "gaia/tree/senegal_date_palm";
    let bush2 = "actor|props/flora/bush_desert_dry_a.xml";
    let bush4 = "actor|props/flora/plant_desert_a.xml";
    let bushes = [biome.bush_medium, bush2, biome.bush_small, bush4];
    let forest = mix![grown(forest_floor, biome.tree1), grown(forest_floor, biome.tree2), forest_floor];
    let forest_oasis = mix![
        grown(biome.forest_floor2, oasis_tree),
        grown(biome.forest_floor2, biome.tree1),
        biome.forest_floor2
    ];

    let height_land = 10.0;
    let height_offset_oasis = -11.0;
    let height_offset_hill1 = 16.0;
    let height_offset_hill2 = 16.0;
    let height_offset_hill3 = 16.0;
    let height_offset_bump = 2.0;
    map.start(height_land, biome.main_terrain);
    let center = map.center();
    let player = map.new_class();
    let hill1 = map.new_class();
    let oasis = map.new_class();
    let forest_class = map.new_class();
    let patch = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let oasis_radius = map.scale(14, 40);
    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());

    if !map.settings.nomad {
        for &position in &players.positions {
            map.create_area(
                clump(disk_area(map.base_radius()), 0.9, 0.5, f64::INFINITY).at(position),
                mark(player),
                ANYWHERE,
            );
        }
    }

    // No decoratives
    map.place_bases(
        &players,
        &Base {
            city: Some(City {
                border: 3.0,
                radius: Some(10.0),
                ..City::new(biome.road_wild, biome.road)
            }),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            trees: Some(Trees::usual(biome.tree1)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(10);
    map.log("Creating dune patches");
    map.create_areas(
        clump(map.scale(40, 150), 0.2, 0.1, 0),
        (cover(biome.tier4_terrain), mark(patch)),
        avoid![patch, 2, player, 0],
        map.scale(5, 20),
    );
    map.progress(15);
    map.log("Creating sand patches");
    map.create_areas(
        clump(map.scale(25, 100), 0.2, 0.1, 0),
        (cover(mix![biome.tier3_terrain, biome.tier2_terrain]), mark(patch)),
        avoid![patch, 2, player, 0],
        map.scale(15, 50),
    );
    map.progress(20);
    map.log("Creating dirt patches");
    map.create_areas(
        clump(map.scale(25, 100), 0.2, 0.1, 0),
        (cover(mix![biome.dirt]), mark(patch)),
        avoid![patch, 2, player, 0],
        map.scale(15, 50),
    );
    map.progress(25);
    map.log("Creating oasis");
    map.create_area(
        clump(disk_area(oasis_radius), 0.6, 0.15, 0).at(center),
        (
            layered(
                terrains![
                    mix![biome.tier3_terrain, forest],
                    mix![biome.shore_blend, forest_oasis],
                    biome.shore_blend,
                    biome.shore,
                    biome.water
                ],
                &[2.0, 3.0, 1.0, 1.0],
            ),
            raise(height_offset_oasis, 8),
            mark(oasis),
        ),
        ANYWHERE,
    );

    map.progress(30);
    map.log("Creating oasis wildlife");
    // Outward from the center until there is a fitting place
    let find_place = |angle: f64, rounded: bool, constraint: Constraint| {
        let mut distance = 0.0;
        loop {
            let place = around(center, distance, angle);
            let place = if rounded { place.round() } else { place };
            distance += 1.0;
            if constraint.allows(map, place) || distance >= map.size() / 2.0 {
                return place;
            }
        }
    };
    let animals = [item(giraffe, 2, 4, 0, 3), item(wildebeest, 3, 5, 0, 3), item(gazelle, 5, 7, 0, 3)];
    let count = round(PI * oasis_radius / 8.0);
    for i in 0..count as usize {
        let place = find_place(2.0 * PI / count * i as f64, true, border(oasis, 0, 3) & avoid![oasis, 0]);
        map.place_group(&group([map.random.pick(&animals).clone()]).marking(food), place, ANYWHERE);
    }

    map.log("Creating oasis fish");
    let count = round(PI * oasis_radius / 16.0);
    for i in 0..count as usize {
        let place = find_place(2.0 * PI / count * i as f64, false, border(oasis, 15, 0) & avoid![food, 5]);
        map.place_group(&group([item(biome.fish, 1, 1, 0, 1)]).marking(food), place, ANYWHERE);
    }
    map.progress(35);
    map.log("Creating level 1 hills");
    let mut hill_areas = map.create_areas(
        clump(map.scale(50, 300), 0.25, 0.1, 0.5),
        (
            layered(terrains![biome.cliff, biome.tier3_terrain], &[1.0]),
            raise(height_offset_hill1, 1),
            mark(hill1),
        ),
        avoid![oasis, 3, player, 0, hill1, 10],
        (map.scale(10, 20), 100),
    );
    map.progress(40);
    map.log("Creating small level 1 hills");
    hill_areas = [
        hill_areas,
        map.create_areas(
            clump(map.scale(25, 150), 0.25, 0.1, 0.5),
            (
                layered(terrains![biome.cliff, biome.tier3_terrain], &[1.0]),
                raise(height_offset_hill2, 1),
                mark(hill1),
            ),
            avoid![oasis, 3, player, 0, hill1, 3],
            (map.scale(15, 25), 100),
        ),
    ]
    .concat();

    map.progress(45);
    map.log("Creating decorative rocks");
    map.scatter_in(
        &hill_areas,
        &group([any_item(&[biome.rock_medium, bush2, biome.bush_small], 3, 8, 0, 2)]),
        border(hill1, 0, 3),
        map.scale(40, 200),
    );

    map.progress(50);
    map.log("Creating level 2 hills");
    map.create_areas_in(
        &hill_areas,
        clump(map.scale(25, 150), 0.25, 0.1, 0),
        (
            layered(terrains![biome.cliff, biome.tier3_terrain], &[1.0]),
            raise(height_offset_hill2, 1),
        ),
        stay![hill1, 0],
        (map.scale(15, 25), 50),
    );

    map.progress(55);
    map.log("Creating level 3 hills");
    map.create_areas(
        clump(map.scale(12, 75), 0.25, 0.1, 0),
        (
            layered(terrains![biome.cliff, biome.tier3_terrain], &[1.0]),
            raise(height_offset_hill3, 1),
        ),
        stay![hill1, 0],
        (map.scale(15, 25), 50),
    );
    map.progress(60);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, 0),
        raise(height_offset_bump, 2),
        avoid![oasis, 0, player, 0, hill1, 2],
        map.scale(100, 200),
    );

    map.progress(65);
    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(500, 2500, 0.5);
    let forest_count = map.scale(8, 36);
    map.create_areas(
        clump(forest_trees / forest_count, 0.15, 0.1, 0.5),
        (cover(mix![biome.tier3_terrain, forest]), mark(forest_class)),
        avoid![player, 1, oasis, 10, forest_class, 10, hill1, 1],
        (forest_count, 50),
    );

    map.progress(70);
    map.log("Creating metal mines");
    map.create_metal_mines(
        biome.metal_small,
        biome.metal_large,
        metal,
        avoid![oasis, 2, forest_class, 0, player, map.scale(15, 25), hill1, 1],
        1,
    );

    map.log("Creating stone mines");
    map.create_stone_mines(
        biome.stone_small,
        biome.stone_large,
        rock,
        avoid![oasis, 2, forest_class, 0, player, map.scale(15, 25), hill1, 1, metal, 10],
        1,
    );
    map.progress(80);
    map.log("Creating gazelles");
    map.scatter(
        &group([item(gazelle, 5, 7, 0, 4)]).marking(food),
        avoid![oasis, 1, forest_class, 0, player, 5, hill1, 1, food, 10],
        map.scale(5, 20),
    );
    map.log("Creating goats");
    map.scatter(
        &group([item(goat, 2, 4, 0, 3)]).marking(food),
        avoid![oasis, 1, forest_class, 0, player, 5, hill1, 1, food, 10],
        map.scale(5, 20),
    );
    map.log("Creating camels");
    map.scatter(
        &group([item(camel, 2, 4, 0, 2)]).marking(food),
        avoid![oasis, 1, forest_class, 0, player, 5, hill1, 1, food, 10],
        map.scale(5, 20),
    );
    map.progress(85);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2],
        avoid![oasis, 1, forest_class, 0, hill1, 1, player, 4, metal, 6, rock, 6],
        forest_class,
        straggler_trees,
    );
    map.progress(90);
    map.log("Creating bushes");
    map.scatter(
        &group([any_item(&bushes, 2, 3, 0, 2)]).overlapping(),
        avoid![oasis, 1, hill1, 1, player, 0, forest_class, 0],
        map.scale(16, 262),
    );
    map.log("Creating more decorative rocks");
    map.scatter(
        &group([item(biome.rock_medium, 1, 2, 0, 2)]).overlapping(),
        avoid![oasis, 1, hill1, 1, player, 0, forest_class, 0],
        map.scale(16, 262),
    );
    map.place_nomads(player, avoid![oasis, 4, forest_class, 1, metal, 4, rock, 4, hill1, 4, food, 2]);
    map.set_water_waviness(1);
    map.set_water_type("clap");
    map.set_water_height(20);
}
