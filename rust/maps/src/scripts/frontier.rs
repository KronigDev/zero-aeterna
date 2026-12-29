//! Frontier: A wild, unknown landscape awaits rival explorers.
use super::common::*;
use crate::scenery::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();

    // Random elevation with a bias towards lower elevations
    let mut rand_elevation = map.random.whole(0, 29);
    if rand_elevation < 25.0 {
        rand_elevation = map.random.whole(1, 4);
    }

    map.start(rand_elevation, biome.main_terrain);

    let scenery = Scenery::new(map, biome.clone());
    let c = scenery.classes;
    map.create_area(Everywhere, mark(c.land), ANYWHERE);
    map.progress(20);

    if !map.settings.nomad {
        scenery.place_bases(
            &map.place_by_pattern(
                map.tiles(map.random.float(0.2, 0.35)),
                map.tiles(map.random.float(0.08, 0.1)),
                map.random.angle(),
            ),
            usual_defence(map),
        );
    }
    map.progress(40);

    let mut features = vec![
        element(
            bluffs,
            avoid![
                c.bluff, 20, c.hill, 10, c.mountain, 20, c.plateau, 15, c.player, 30, c.valley, 5, c.water, 7
            ],
            size::ALL,
            mix::ALL,
            amount::ALL,
        )
        .on_height(rand_elevation),
        element(
            hills,
            avoid![
                c.bluff, 5, c.hill, 15, c.mountain, 2, c.plateau, 15, c.player, 20, c.valley, 2, c.water, 2
            ],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
        element(
            mountains,
            avoid![c.bluff, 20, c.mountain, 25, c.plateau, 15, c.player, 20, c.valley, 10, c.water, 15],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
        element(
            plateaus,
            avoid![
                c.bluff, 20, c.mountain, 25, c.plateau, 25, c.plateau, 25, c.player, 40, c.valley, 10, c.water, 15
            ],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
    ];

    if rand_elevation < 4.0 {
        features.push(element(
            lakes,
            avoid![
                c.bluff, 7, c.hill, 2, c.mountain, 15, c.plateau, 10, c.player, 20, c.valley, 10, c.water, 25
            ],
            &[size::SMALL],
            mix::ALL,
            amount::ALL,
        ));
    }

    if rand_elevation > 20.0 {
        features.push(
            element(
                valleys,
                avoid![
                    c.bluff, 5, c.hill, 5, c.mountain, 25, c.plateau, 20, c.player, 40, c.valley, 15, c.water, 10
                ],
                size::ALL,
                mix::ALL,
                amount::ALL,
            )
            .on_height(rand_elevation),
        );
    }

    scenery.add_shuffled(&features);
    map.progress(50);

    scenery.add(&[
        element(
            patches,
            avoid![
                c.bluff, 2, c.dirt, 5, c.forest, 2, c.mountain, 2, c.plateau, 2, c.player, 12, c.water, 3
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
    map.progress(60);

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
    map.progress(70);

    scenery.add_shuffled(&[
        element(
            fruits,
            avoid![
                c.berries, 30, c.bluff, 5, c.forest, 5, c.metal, 10, c.mountain, 2, c.plateau, 2, c.player, 20, c.rock, 10, c.water, 3
            ],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
        element(
            game,
            avoid![
                c.animals, 20, c.bluff, 5, c.forest, 2, c.metal, 2, c.mountain, 1, c.plateau, 2, c.player, 20, c.rock, 2, c.water, 3
            ],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
        element(
            straggler_trees,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 7, c.metal, 2, c.mountain, 1, c.plateau, 2, c.player, 12, c.rock, 2, c.water, 5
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
            c.bluff, 4, c.water, 4, c.forest, 1, c.metal, 4, c.rock, 4, c.mountain, 4, c.plateau, 4, c.animals, 2
        ],
    );
}
