//! Ambush: High bluffs overlook the terrain below.
use super::common::*;
use crate::scenery::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let height_land = 2.0;
    map.start(height_land, biome.main_terrain);
    let center = map.center();

    let scenery = Scenery::new(map, biome.clone());
    let c = scenery.classes;
    let bluffs_passage = map.new_class();
    let nomad_area = map.new_class();
    map.create_area(Everywhere, mark(c.land), ANYWHERE);
    map.progress(10);

    let players = map.place_by_pattern(
        map.tiles(map.random.float(0.25, 0.35)),
        map.tiles(map.random.float(0.08, 0.1)),
        map.random.angle(),
    );
    scenery.place_bases(&players, usual_defence(map));

    if !map.settings.nomad {
        scenery.keep_bluffs_off(&players.positions, map.base_radius());
    }

    map.progress(20);

    scenery.add(&[
        element(
            bluffs,
            avoid![c.bluff_ignore, 0],
            &[size::NORMAL, size::BIG, size::HUGE],
            &[mix::SAME],
            &[amount::MANY],
        )
        .on_height(height_land),
        element(
            hills,
            avoid![c.bluff, 5, c.hill, 15, c.player, 20],
            &[size::NORMAL, size::BIG],
            &[mix::NORMAL],
            &[amount::TONS],
        ),
    ]);
    map.progress(30);

    if !map.settings.nomad {
        scenery.create_bluff_passages(&players.positions, Some(bluffs_passage));
    }

    scenery.add(&[
        element(
            patches,
            avoid![
                c.bluff, 2, bluffs_passage, 4, c.dirt, 5, c.forest, 2, c.mountain, 2, c.player, 12, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
        element(
            plants,
            avoid![c.bluff, 2, bluffs_passage, 4, c.forest, 2, c.mountain, 2, c.player, 12, c.water, 3],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
    ]);
    map.progress(50);

    // Forests on bluffs
    // Forests on mainland
    scenery.add_shuffled(&[
        element(
            metal,
            avoid![
                bluffs_passage, 4, c.berries, 5, c.forest, 3, c.mountain, 2, c.player, 30, c.rock, 10, c.metal, 20, c.water, 3
            ] & stay![c.bluff, 5],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::TONS],
        ),
        element(
            stone,
            avoid![
                bluffs_passage, 4, c.berries, 5, c.forest, 3, c.mountain, 2, c.player, 30, c.rock, 20, c.metal, 10, c.water, 3
            ] & stay![c.bluff, 5],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::TONS],
        ),
        element(
            forests,
            avoid![
                bluffs_passage, 4, c.forest, 6, c.metal, 3, c.mountain, 5, c.player, 20, c.rock, 3, c.water, 2
            ] & stay![c.bluff, 5],
            &[size::BIG],
            &[mix::NORMAL],
            &[amount::TONS],
        ),
        element(
            forests,
            avoid![
                bluffs_passage, 4, c.bluff, 10, c.forest, 10, c.metal, 3, c.mountain, 5, c.player, 20, c.rock, 3, c.water, 2
            ],
            &[size::SMALL],
            &[mix::SAME],
            &[amount::NORMAL],
        ),
    ]);
    map.progress(70);

    scenery.add_shuffled(&[
        element(
            fruits,
            avoid![
                c.bluff, 5, bluffs_passage, 4, c.forest, 5, c.metal, 10, c.mountain, 2, c.player, 20, c.rock, 10, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::FEW],
        ),
        element(
            game,
            avoid![
                c.bluff, 5, bluffs_passage, 4, c.forest, 2, c.metal, 2, c.mountain, 1, c.player, 12, c.rock, 2, c.water, 3
            ],
            &[size::SMALL],
            &[mix::SIMILAR],
            &[amount::FEW],
        ),
        element(
            straggler_trees,
            avoid![
                c.berries, 5, c.bluff, 5, bluffs_passage, 4, c.forest, 7, c.metal, 2, c.mountain, 1, c.player, 12, c.rock, 2, c.water, 5
            ],
            &[size::TINY],
            &[mix::SAME],
            &[amount::MANY],
        ),
    ]);
    map.progress(90);

    if map.settings.nomad {
        map.log("Preventing units to be spawned at the map border");
        map.create_area(disk(map.size() / 2.0 - map.scale(15, 35)).at(center), mark(nomad_area), ANYWHERE);

        map.place_nomads(
            c.player,
            stay![nomad_area, 0]
                & avoid![
                    c.bluff, 2, c.water, 4, c.forest, 1, c.metal, 4, c.rock, 4, c.mountain, 4, c.animals, 2
                ],
        );
    }
}
