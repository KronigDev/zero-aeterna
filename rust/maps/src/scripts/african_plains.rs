//! African Plains: The central region of the vast continent of Africa, birthplace of humanity.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    // Pick some biome defaults and overload a few settings.
    let cliff = mix!["savanna_cliff_a", "savanna_cliff_a_red", "savanna_cliff_b", "savanna_cliff_b_red"];
    let citytiles = "savanna_tile_a";
    let baobab = *map
        .random
        .pick(&["gaia/tree/baobab", "gaia/tree/baobab_3_mature", "gaia/tree/acacia"]);
    let palm = "gaia/tree/bush_tropic";
    let palm2 = "gaia/tree/cretan_date_palm_short";
    let berry_bush = "gaia/fruit/berry_01";
    let wildebeest = "gaia/fauna_wildebeest";
    let zebra = "gaia/fauna_zebra";
    let rhino = "gaia/fauna_rhinoceros_white";
    let lion = "gaia/fauna_lion";
    let lioness = "gaia/fauna_lioness";
    let hawk = "birds/buzzard";
    let giraffe = "gaia/fauna_giraffe";
    let giraffe2 = "gaia/fauna_giraffe_infant";
    let gazelle = "gaia/fauna_gazelle";
    let elephant = "gaia/fauna_elephant_african_bush";
    let elephant2 = "gaia/fauna_elephant_african_infant";
    let crocodile = "gaia/fauna_crocodile_nile";
    let forest = mix![
        grown(biome.tier3_terrain, palm),
        grown(biome.tier3_terrain, palm2),
        biome.tier3_terrain
    ];
    let height_sea_ground = -5.0;
    let height_land = 2.0;
    let height_cliff = 3.0;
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

    // No decoratives
    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(biome.main_terrain, citytiles)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([
                biome.metal_large.into(),
                BaseMine::Formation(biome.stone_small, biome.dirt),
            ])),
            trees: Some(Trees {
                distance: (15.0, 16.0),
                spread: (2.0, 6.0),
                ..Trees::new(baobab, map.scale(3, 12))
            }),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(20);

    // The specificity of this map is a bunch of watering holes & hills making
    // it somewhat cluttered.
    let nb_hills = map.scale(6, 16);
    let nb_watering_holes = map.scale(4, 10);
    {
        map.log("Creating hills");
        map.create_hills(
            terrains![biome.tier4_terrain, cliff, biome.tier2_terrain],
            avoid![player, 30, hill, 15],
            hill,
            nb_hills,
        );
        map.progress(30);
        map.log("Creating water holes");
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), map.scale(60, 100).floor(), f64::INFINITY),
            (
                layered(terrains![biome.shore, biome.water], &[1.0]),
                level(height_sea_ground, 7),
                mark(water),
            ),
            avoid![player, 22, water, 8, hill, 2],
            nb_watering_holes,
        );

        map.progress(45);
        map.cover_heights(height_cliff, f64::INFINITY, Limits::Neither, cliff);
    }

    map.create_bumps(avoid![water, 2, player, 20]);
    map.log("Creating forests");

    map.create_default_forests(
        Forest::new(biome.main_terrain, forest, biome.tier3_terrain, forest, forest),
        avoid![player, 20, forest_class, 15, hill, 0, water, 2],
        forest_class,
        map.scale(200, 1000),
    );
    map.progress(50);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![mix![biome.tier3_terrain, biome.dirt], mix![biome.tier4_terrain, biome.dirt]],
        &[2.0],
        avoid![water, 3, forest_class, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );
    map.progress(55);
    map.log("Creating shrubs");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        biome.tier2_terrain,
        avoid![water, 3, forest_class, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );
    map.progress(60);
    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        biome.tier1_terrain,
        avoid![water, 3, forest_class, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );
    map.progress(65);
    map.log("Creating metal mines");
    map.create_metal_mines(
        biome.metal_small,
        biome.metal_large,
        metal,
        avoid![water, 4, forest_class, 1, player, map.scale(20, 35), hill, 1],
        1,
    );

    map.log("Creating stone mines");
    map.create_stone_mines(
        biome.stone_small,
        biome.stone_large,
        rock,
        avoid![water, 4, forest_class, 1, player, map.scale(20, 35), hill, 1, metal, 10],
        1,
    );

    map.progress(70);

    map.create_decoration(
        [
            (vec![item(biome.bush_medium, 1, 3, 0, 1)], map.scale_area(8)),
            (vec![item(biome.rock_medium, 1, 2, 0, 1)], map.scale_area(8)),
        ],
        avoid![water, 0, forest_class, 0, player, 0, hill, 0],
    );
    map.progress(75);

    // Roaming animals
    {
        let place_roaming = |name, objs| {
            map.log(&format!("Creating roaming {name}"));
            map.place_groups(
                &group(objs).marking(food),
                avoid![water, 3, player, 20, food, 11, hill, 4],
                (map.scale(3, 9), 50),
            );
        };

        place_roaming("giraffes", [item(giraffe, 2, 4, 0, 4), item(giraffe2, 0, 2, 0, 4)]);
        place_roaming("elephants", [item(elephant, 2, 4, 0, 4), item(elephant2, 0, 2, 0, 4)]);
        place_roaming("lions", [item(lion, 0, 1, 0, 4), item(lioness, 2, 3, 0, 4)]);

        // Other roaming animals
        map.create_food(
            [
                (vec![item(hawk, 1, 1, 0, 3)], 3 * player_count),
                (vec![item(gazelle, 3, 5, 0, 3)], 3 * player_count),
                (vec![item(zebra, 3, 5, 0, 3)], 3 * player_count),
                (vec![item(wildebeest, 4, 6, 0, 3)], 3 * player_count),
                (vec![item(rhino, 1, 1, 0, 3)], 3 * player_count),
            ],
            avoid![food, 20, water, 5, hill, 2, player, 16],
            food,
        );
    }

    // Animals that hang around watering holes
    {
        // There are few places for them, so many have to be tried.
        let place_watering_hole_animals = |name, objs, number_of_groups| {
            map.log(&format!("Creating {name} around watering holes"));
            map.place_groups(&group(objs).marking(food), border(water, 6, 3), (number_of_groups, 50));
        };
        place_watering_hole_animals("crocodiles", [item(crocodile, 2, 3, 0, 3)], nb_watering_holes * 0.8);
        place_watering_hole_animals("zebras", [item(zebra, 2, 5, 0, 3)], nb_watering_holes);
        place_watering_hole_animals("gazelles", [item(gazelle, 2, 5, 0, 3)], nb_watering_holes);
    }

    map.log("Creating other food sources");
    map.create_food(
        [(
            vec![item(berry_bush, 5, 7, 0, 4)],
            map.random.whole(1, 4) * player_count as f64 + 2.0,
        )],
        avoid![water, 3, forest_class, 2, player, 20, hill, 3, food, 10],
        food,
    );

    map.create_food(
        [(vec![item(biome.fish, 2, 3, 0, 2)], 15 * player_count)],
        avoid![food, 20] & stay![water, 6],
        food,
    );
    map.progress(85);
    map.log("Creating straggler baobabs");
    map.place_groups(
        &group([item(baobab, 1, 1, 0, 3)]).marking(forest_class),
        avoid![water, 0, forest_class, 2, hill, 3, player, 12, metal, 4, rock, 4],
        map.scale(15, 75),
    );

    map.place_nomads(player, avoid![water, 4, forest_class, 1, metal, 4, rock, 4, hill, 4, food, 2]);

    // Adjust some biome settings;
    map.set_sky("sunny");
    map.set_water_type("clap");
}
