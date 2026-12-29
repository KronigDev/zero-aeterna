//! Biomes say what grows and lives on a map and how its ground looks.
use crate::map::RandomMap;
use crate::terrain::{Name, Terrain, name};
use crate::vector::Number;
use serde_json::Value;
use std::f64::consts::PI;
use std::path::Path;

#[derive(Clone)]
pub struct Biome {
    pub id: Name,
    pub main_terrain: Terrain,
    pub tier1_terrain: Terrain,
    pub tier2_terrain: Terrain,
    pub tier3_terrain: Terrain,
    pub tier4_terrain: Terrain,
    pub forest_floor1: Name,
    pub forest_floor2: Name,
    pub cliff: Terrain,
    pub hill: Terrain,
    pub dirt: Terrain,
    pub road: Terrain,
    pub road_wild: Terrain,
    pub shore: Terrain,
    pub shore_blend: Terrain,
    /// Ground below the water.
    pub water: Terrain,
    pub tree1: Name,
    pub tree2: Name,
    pub tree3: Name,
    pub tree4: Name,
    pub tree5: Name,
    pub fruit_bush: Name,
    pub starting_animal: Name,
    pub fish: Name,
    pub main_huntable_animal: Name,
    pub secondary_huntable_animal: Name,
    pub stone_large: Name,
    pub stone_small: Name,
    pub metal_large: Name,
    pub metal_small: Name,
    pub grass: Name,
    pub grass_short: Name,
    pub reeds: Name,
    pub lilies: Name,
    pub rock_large: Name,
    pub rock_medium: Name,
    pub bush_medium: Name,
    pub bush_small: Name,
    pub dead_tree: Name,
    values: Value,
}

impl RandomMap<'_> {
    /// Number of trees in forests and outside of them, for all trees on tiny and on giant maps and the share that stands in forests.
    pub fn tree_counts(&self, min: impl Number, max: impl Number, forest_share: f64) -> (f64, f64) {
        let all = self.scale(min, max);
        (forest_share * all, (1.0 - forest_share) * all)
    }
}

fn read(root: &Path, id: &str) -> Result<Value, String> {
    let path = root.join("maps/random/biomes").join(format!("{id}.json"));
    let text = std::fs::read_to_string(&path).map_err(|e| format!("{}: {e}", path.display()))?;
    serde_json::from_str(&text).map_err(|e| format!("{}: {e}", path.display()))
}

/// Lay one tree of values over another.
fn merge(below: &mut Value, above: Value) {
    match (below, above) {
        (Value::Object(below), Value::Object(above)) => above
            .into_iter()
            .for_each(|(key, value)| merge(below.entry(key).or_insert(Value::Null), value)),
        (below, above) => *below = above,
    }
}

fn terrain(value: &Value) -> Terrain {
    match value {
        Value::Array(choices) => Terrain::mixed(choices.iter().map(terrain).collect()),
        other => Terrain::Bare(name(other.as_str().unwrap_or_default())),
    }
}

/// Identifiers of all biomes whose name begins like this.
pub fn biomes(root: &Path, prefix: &str) -> Vec<String> {
    let mut found = Vec::new();
    for folder in std::fs::read_dir(root.join("maps/random/biomes")).into_iter().flatten().flatten() {
        for file in std::fs::read_dir(folder.path()).into_iter().flatten().flatten() {
            if let (Some(folder), Some(file)) = (folder.file_name().to_str(), file.path().file_stem().and_then(|s| s.to_str())) {
                found.push(format!("{folder}/{file}"));
            }
        }
    }
    found.retain(|id| id.starts_with(prefix));
    found.sort_unstable();
    found
}

impl Biome {
    pub fn load(map: &RandomMap, id: &str) -> Self {
        let part = |id: &str| {
            read(map.root, id).unwrap_or_else(|e| {
                map.fail(e);
                Value::Null
            })
        };
        let mut values = part("default");
        map.environment.borrow_mut().apply("", &values["Environment"]);
        map.set_sky(map.random.pick(&["default", "cirrus", "cumulus", "sunny"]));
        map.set_sun_rotation(map.random.angle());
        map.set_sun_elevation(PI * map.random.float(1.0 / 6.0, 1.0 / 3.0));
        let own = part(id);
        map.environment.borrow_mut().apply("", &own["Environment"]);
        merge(&mut values, own);
        let mut biome = Self::read(name(id), values);
        biome.vary(map);
        biome
    }

    fn read(id: Name, values: Value) -> Self {
        let ground = |key: &str| terrain(&values["Terrains"][key]);
        let floor = |key: &str| name(values["Terrains"][key].as_str().unwrap_or_default());
        let object = |key: &str| name(values["Gaia"][key].as_str().unwrap_or_default());
        let actor = |key: &str| name(values["Decoratives"][key].as_str().unwrap_or_default());
        Self {
            id,
            main_terrain: ground("mainTerrain"),
            tier1_terrain: ground("tier1Terrain"),
            tier2_terrain: ground("tier2Terrain"),
            tier3_terrain: ground("tier3Terrain"),
            tier4_terrain: ground("tier4Terrain"),
            forest_floor1: floor("forestFloor1"),
            forest_floor2: floor("forestFloor2"),
            cliff: ground("cliff"),
            hill: ground("hill"),
            dirt: ground("dirt"),
            road: ground("road"),
            road_wild: ground("roadWild"),
            shore: ground("shore"),
            shore_blend: ground("shoreBlend"),
            water: ground("water"),
            tree1: object("tree1"),
            tree2: object("tree2"),
            tree3: object("tree3"),
            tree4: object("tree4"),
            tree5: object("tree5"),
            fruit_bush: object("fruitBush"),
            starting_animal: object("startingAnimal"),
            fish: object("fish"),
            main_huntable_animal: object("mainHuntableAnimal"),
            secondary_huntable_animal: object("secondaryHuntableAnimal"),
            stone_large: object("stoneLarge"),
            stone_small: object("stoneSmall"),
            metal_large: object("metalLarge"),
            metal_small: object("metalSmall"),
            grass: actor("grass"),
            grass_short: actor("grassShort"),
            reeds: actor("reeds"),
            lilies: actor("lillies"),
            rock_large: actor("rockLarge"),
            rock_medium: actor("rockMedium"),
            bush_medium: actor("bushMedium"),
            bush_small: actor("bushSmall"),
            dead_tree: actor("tree"),
            values,
        }
    }

    /// Some biomes look different every time.
    fn vary(&mut self, map: &RandomMap) {
        let random = &map.random;
        match self.id {
            "generic/aegean" => {
                random.share();
                (self.tree1, self.tree2) = ("gaia/tree/cypress_wild", "gaia/tree/pine_maritime_short");
                self.tree3 = random.pick(&[
                    "gaia/tree/olive",
                    "gaia/tree/juniper_prickly",
                    "gaia/tree/date_palm",
                    "gaia/tree/cretan_date_palm_short",
                    "gaia/tree/medit_fan_palm",
                ]);
                random.share();
                (self.tree4, self.tree5) = ("gaia/tree/poplar_lombardy", "gaia/tree/carob");
                self.fruit_bush = random.pick(&["gaia/fruit/berry_01", "gaia/fruit/grapes"]);
            }
            "generic/nubia" => {
                self.main_huntable_animal = random.pick(&[
                    "gaia/fauna_wildebeest",
                    "gaia/fauna_zebra",
                    "gaia/fauna_giraffe",
                    "gaia/fauna_elephant_african_bush",
                    "gaia/fauna_gazelle",
                ]);
                self.tree3 = random.pick(&["gaia/tree/baobab_4_dead", "gaia/tree/baobab_3_mature"]);
                (self.tree4, self.tree5) = *random.pick(&[
                    ("gaia/tree/date_palm", "gaia/tree/acacia"),
                    ("gaia/tree/date_palm", "gaia/tree/palm_doum"),
                    ("gaia/tree/baobab_3_mature", "gaia/tree/bush_tropic"),
                ]);
            }
            "generic/sahara" => {
                (self.tree1, self.tree2) = *random.pick(&[
                    ("gaia/tree/cretan_date_palm_short", "gaia/tree/date_palm"),
                    ("gaia/tree/date_palm", "gaia/tree/cretan_date_palm_tall"),
                ]);
                self.tree4 = random.pick(&["gaia/tree/date_palm", "gaia/tree/cretan_date_palm_patch"]);
                self.tree5 = self.tree4;
            }
            "generic/savanna" => {
                self.main_huntable_animal = random.pick(&[
                    "gaia/fauna_wildebeest", "gaia/fauna_zebra", "gaia/fauna_giraffe", "gaia/fauna_gazelle",
                ]);
            }
            "generic/temperate" => self.vary_temperate(map),
            _ => {}
        }
    }

    fn vary_temperate(&mut self, map: &RandomMap) {
        let [main, floor1, floor2, tier1, tier2, tier3, tier4] = if map.random.coin() {
            [
                "temperate_grass_04",
                "temperate_forestfloor_01",
                "temperate_forestfloor_02",
                "temperate_grass_dirt_02",
                "temperate_grass_03",
                "temperate_grass_04",
                "temperate_grass_01",
            ]
        } else {
            [
                "temperate_grass_05",
                "temperate_forestfloor_02_autumn",
                "temperate_forestfloor_01_autumn",
                "temperate_grass_dirt_01",
                "temperate_grass_dirt_02",
                "temperate_grass_mud_01",
                "temperate_grass_02",
            ]
        };
        (self.main_terrain, self.forest_floor1, self.forest_floor2) = (main.into(), floor1, floor2);
        (self.tier1_terrain, self.tier2_terrain, self.tier3_terrain, self.tier4_terrain) =
            (tier1.into(), tier2.into(), tier3.into(), tier4.into());
        (self.tree1, self.tree2) = *map.random.pick(&[
            ("gaia/tree/oak", "gaia/tree/oak_hungarian"),
            ("gaia/tree/oak_holly", "gaia/tree/maple"),
            ("gaia/tree/oak_hungarian", "gaia/tree/oak_holly"),
        ]);
        (self.tree4, self.tree5) = *map.random.pick(&[
            ("gaia/tree/pine", "gaia/tree/pine_maritime"),
            ("gaia/tree/pine", "gaia/tree/pine"),
            ("gaia/tree/pine_maritime", "gaia/tree/pine_maritime"),
        ]);
    }

    /// Number of trees in forests and outside of them, multiplied by a factor.
    pub fn tree_counts(&self, map: &RandomMap, factor: impl Number) -> (f64, f64) {
        let (min, max) = self.amounts("trees");
        let forest_share = self.values["ResourceCounts"]["trees"]["forestProbability"]
            .as_f64()
            .unwrap_or_default();
        map.tree_counts(min * factor.number(), max * factor.number(), forest_share)
    }

    // Values that only a few biomes have, by the name in their file.

    pub fn terrain(&self, key: &str) -> Terrain {
        terrain(&self.values["Terrains"][key])
    }

    pub fn object(&self, key: &str) -> Name {
        name(self.values["Gaia"][key].as_str().unwrap_or_default())
    }

    /// Empty if the biome has none.
    pub fn actor(&self, key: &str) -> Name {
        name(self.values["Decoratives"][key].as_str().unwrap_or_default())
    }

    pub fn height(&self, key: &str) -> f64 {
        self.values["Heights"][key].as_f64().unwrap_or_default()
    }

    /// How much there is of a resource on the smallest and on the largest map.
    pub fn amounts(&self, resource: &str) -> (f64, f64) {
        let amount = |kind| self.values["ResourceCounts"][resource][kind].as_f64().unwrap_or_default();
        (amount("min"), amount("max"))
    }

    /// The water is ice.
    pub fn is_frozen(&self) -> bool {
        self.values["Environment"]["Water"]["Frozen"].as_bool().unwrap_or_default()
    }
}
