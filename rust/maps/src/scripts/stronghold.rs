//! Stronghold: Teams start off with nearly adjacent civic centers, offering easy military and construction cooperation.
use super::common::*;
use crate::scenery::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let height_land = 30.0;
    map.start(height_land, biome.main_terrain);

    let scenery = Scenery::new(map, biome.clone());
    let c = scenery.classes;

    map.create_area(Everywhere, mark(c.land), ANYWHERE);
    map.progress(20);

    let players = map.place_as(
        "stronghold",
        map.tiles(map.random.float(0.2, 0.35)),
        map.tiles(map.random.float(0.05, 0.1)),
        map.random.angle(),
    );
    scenery.place_bases(&players, Defence::None);
    scenery.keep_bluffs_off(&players.positions, map.base_radius());
    map.progress(30);

    scenery.add_shuffled(&[
        element(
            bluffs,
            avoid![
                c.bluff, 20, c.hill, 5, c.mountain, 20, c.plateau, 20, c.player, 30, c.valley, 5, c.water, 7
            ],
            &[size::BIG, size::HUGE],
            mix::ALL,
            amount::ALL,
        )
        .on_height(height_land),
        element(
            hills,
            avoid![
                c.bluff, 5, c.hill, 15, c.mountain, 2, c.plateau, 2, c.player, 20, c.valley, 2, c.water, 2
            ],
            &[size::NORMAL, size::BIG],
            mix::ALL,
            amount::ALL,
        ),
        element(
            mountains,
            avoid![c.bluff, 20, c.mountain, 25, c.plateau, 20, c.player, 20, c.valley, 10, c.water, 15],
            &[size::BIG, size::HUGE],
            mix::ALL,
            amount::ALL,
        ),
        element(
            plateaus,
            avoid![c.bluff, 20, c.mountain, 25, c.plateau, 25, c.player, 40, c.valley, 10, c.water, 15],
            &[size::BIG, size::HUGE],
            mix::ALL,
            amount::ALL,
        ),
        element(
            valleys,
            avoid![
                c.bluff, 5, c.hill, 5, c.mountain, 25, c.plateau, 10, c.player, 40, c.valley, 15, c.water, 10
            ],
            &[size::NORMAL, size::BIG],
            mix::ALL,
            amount::ALL,
        )
        .on_height(height_land),
    ]);

    if !map.settings.nomad {
        scenery.create_bluff_passages(&players.positions, None);
    }

    map.progress(60);

    scenery.add(&[
        element(
            patches,
            avoid![
                c.bluff, 2, c.dirt, 5, c.forest, 2, c.mountain, 2, c.plateau, 2, c.player, 12, c.valley, 5, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
        element(
            plants,
            avoid![c.bluff, 2, c.forest, 2, c.mountain, 2, c.plateau, 2, c.player, 12, c.water, 3],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
    ]);
    map.progress(70);

    scenery.add_shuffled(&[
        element(
            metal,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 3, c.mountain, 2, c.plateau, 2, c.player, 30, c.rock, 10, c.metal, 20, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            amount::ALL,
        ),
        element(
            stone,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 3, c.mountain, 2, c.plateau, 2, c.player, 30, c.rock, 20, c.metal, 10, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            amount::ALL,
        ),
        element(
            forests,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 18, c.metal, 3, c.mountain, 5, c.plateau, 5, c.player, 20, c.rock, 3, c.water, 2
            ],
            size::ALL,
            mix::ALL,
            &[amount::FEW, amount::NORMAL, amount::MANY, amount::TONS],
        ),
    ]);
    map.progress(80);

    scenery.add_shuffled(&[
        element(
            fruits,
            avoid![
                c.berries, 30, c.bluff, 5, c.forest, 5, c.metal, 10, c.mountain, 2, c.plateau, 2, c.player, 20, c.rock, 10, c.spine, 2,
                c.water, 3
            ],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
        element(
            game,
            avoid![
                c.animals, 20, c.bluff, 5, c.forest, 2, c.metal, 2, c.mountain, 1, c.plateau, 2, c.player, 20, c.rock, 2, c.spine, 2,
                c.water, 3
            ],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
        element(
            straggler_trees,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 7, c.metal, 2, c.mountain, 1, c.plateau, 2, c.player, 12, c.rock, 2, c.spine, 2,
                c.water, 5
            ],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
    ]);
    map.progress(90);

    map.place_nomads(
        c.player,
        avoid![
            c.bluff, 4, c.plateau, 4, c.forest, 1, c.metal, 4, c.rock, 4, c.mountain, 4, c.animals, 2
        ],
    );
}
