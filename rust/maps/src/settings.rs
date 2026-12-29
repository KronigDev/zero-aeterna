//! What was chosen for the match, as far as the maps care about it.
use crate::Request;
use crate::biome::biomes;
use crate::random::Random;
use crate::terrain::{Name, name};
use serde::{Deserialize, Deserializer};
use serde_json::{Map, Value, json};
use std::collections::BTreeMap;
use std::path::Path;

/// What the maps need to know about a people.
pub(crate) struct Civ {
    /// Templates and numbers of the first building and units.
    pub start: Vec<(Name, usize)>,
    pub wall_sets: Vec<String>,
    /// Can be chosen for a match.
    selectable: bool,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(rename_all = "PascalCase")]
pub struct Player {
    pub civ: String,
    /// -1 means no team.
    #[serde(default = "no_team")]
    pub team: i32,
}

fn no_team() -> i32 {
    -1
}

#[derive(Clone, Debug, Default, Deserialize)]
#[serde(default, rename_all = "PascalCase")]
pub struct Settings {
    #[serde(skip)]
    pub players: Vec<Player>,
    #[serde(deserialize_with = "kept")]
    pub biome: Name,
    #[serde(deserialize_with = "kept")]
    pub player_placement: Name,
    #[serde(deserialize_with = "kept")]
    pub landscape: Name,
    #[serde(deserialize_with = "kept")]
    pub daytime: Name,
    #[serde(rename = "waterLevel", deserialize_with = "kept")]
    pub water_level: Name,
    /// From 1 for very easy to 5.
    pub trigger_difficulty: u32,
    pub starting_resources: f64,
    pub nomad: bool,
    pub circular_map: bool,
}

fn kept<'de, D: Deserializer<'de>>(source: D) -> Result<Name, D::Error> {
    String::deserialize(source).map(|text| name(&text))
}

/// Lists of choices in the files of the maps, which do not belong into the settings of a match.
const CHOICES: [&str; 5] = [
    "SupportedBiomes",
    "PlayerPlacements",
    "Landscapes",
    "WaterLevels",
    "SupportedTriggerDifficulties",
];

impl Settings {
    /// Settings for the script and all settings of the match: those of the map with the requested ones on top and everything random decided.
    pub(crate) fn new(root: &Path, map: &Value, request: &Request, civs: &BTreeMap<String, Civ>) -> Result<(Self, String), String> {
        let map = map.as_object().ok_or("the map has no settings")?;
        // Not the numbers of the script, so that a chosen and a random biome give the same map.
        let random = Random::new(!request.seed);
        let mut all = map.clone();
        CHOICES
            .iter()
            .chain(&["Daytime", "SeaLevelRise"])
            .for_each(|key| drop(all.remove(*key)));
        for (key, value) in request.settings.as_object().ok_or("the settings of a match have to be an object")? {
            if key == "TriggerScripts" {
                let scripts = all
                    .entry(key)
                    .or_insert_with(|| json!([]))
                    .as_array_mut()
                    .ok_or("TriggerScripts have to be a list")?;
                let new: Vec<Value> = value
                    .as_array()
                    .into_iter()
                    .flatten()
                    .filter(|s| !scripts.contains(s))
                    .cloned()
                    .collect();
                scripts.extend(new);
            } else {
                all.insert(key.clone(), value.clone());
            }
        }
        all.insert("Size".to_owned(), request.size.into());
        all.insert("Seed".to_owned(), request.seed.into());
        for (key, choices) in choices(root, map) {
            let wanted = all.get(key).and_then(Value::as_str).unwrap_or("random");
            let chosen = if !wanted.starts_with("random") || wanted == "randomGroup" {
                if !choices.iter().any(|(_, id)| id == wanted) {
                    return Err(format!("this map has no {key} '{wanted}'"));
                }
                wanted.to_owned()
            } else {
                let of_group: Vec<&(String, String)> = choices.iter().filter(|(group, _)| wanted == "random" || group == wanted).collect();
                random
                    .pick(if of_group.is_empty() {
                        return Err(format!("this map has no {key} '{wanted}'"));
                    } else {
                        &of_group
                    })
                    .1
                    .clone()
            };
            all.insert(key.to_owned(), chosen.into());
        }
        // Without choices there is nothing to be chosen.
        for (key, choices) in [
            ("Biome", "SupportedBiomes"),
            ("PlayerPlacement", "PlayerPlacements"),
            ("Landscape", "Landscapes"),
            ("Daytime", "Daytime"),
        ] {
            if !map.contains_key(choices) {
                all.remove(key);
            }
        }
        if let Some(rise) = map.get("SeaLevelRise") {
            all.entry("SeaLevelRiseTime").or_insert_with(|| rise["Default"].clone());
        }
        if let Some(level) = map
            .get("WaterLevels")
            .and_then(Value::as_array)
            .and_then(|levels| levels.iter().find(|l| l["Default"] == true))
        {
            all.entry("waterLevel").or_insert_with(|| level["Name"].clone());
        }
        if map.contains_key("SupportedTriggerDifficulties") {
            all.entry("TriggerDifficulty").or_insert(json!(3));
        }
        let players = players(civs, &mut all, &random)?;
        let mut settings: Self = serde_json::from_value(Value::Object(all.clone())).map_err(|e| e.to_string())?;
        settings.players = players;
        if settings.trigger_difficulty == 0 {
            settings.trigger_difficulty = 3;
        }
        Ok((settings, Value::Object(all).to_string()))
    }
}

/// What can be chosen by setting: pairs of a group and an identifier.
fn choices(root: &Path, map: &Map<String, Value>) -> Vec<(&'static str, Vec<(String, String)>)> {
    let text = |value: &Value| value.as_str().unwrap_or_default().to_owned();
    let list = |key: &str| map.get(key).and_then(Value::as_array).into_iter().flatten();
    let plain = |id: String| (String::new(), id);
    let mut found = Vec::new();
    match map.get("SupportedBiomes") {
        Some(Value::String(prefix)) => found.push(("Biome", biomes(root, prefix).into_iter().map(plain).collect())),
        Some(_) => found.push(("Biome", list("SupportedBiomes").map(|b| plain(text(b))).collect())),
        None => {}
    }
    if map.contains_key("PlayerPlacements") {
        found.push(("PlayerPlacement", list("PlayerPlacements").map(|p| plain(text(p))).collect()));
    }
    if map.contains_key("Daytime") {
        found.push(("Daytime", list("Daytime").map(|d| plain(text(&d["Id"]))).collect()));
    }
    if map.contains_key("Landscapes") {
        let items = |group: &Value| group["Items"].as_array().cloned().unwrap_or_default();
        found.push((
            "Landscape",
            list("Landscapes")
                .flat_map(|g| items(g).into_iter().map(|i| (text(&g["Id"]), text(&i["Id"]))))
                .collect(),
        ));
    }
    found
}

/// Players without gaia. Peoples that are not chosen yet are chosen here and written back into the settings.
fn players(civs: &BTreeMap<String, Civ>, all: &mut Map<String, Value>, random: &Random) -> Result<Vec<Player>, String> {
    let list = all
        .entry("PlayerData")
        .or_insert_with(|| json!([null, {}, {}]))
        .as_array_mut()
        .ok_or("PlayerData has to be a list")?;
    if list.first().is_some_and(|first| first.is_object() && first["Civ"] != "gaia") {
        list.insert(0, Value::Null);
    }
    let peoples: Vec<&String> = civs.iter().filter(|(_, civ)| civ.selectable).map(|(code, _)| code).collect();
    for player in list.iter_mut().skip(1) {
        if !player.is_object() {
            *player = json!({});
        }
        if matches!(player["Civ"].as_str(), None | Some("random" | "")) {
            player["Civ"] = random.pick(&peoples).as_str().into();
        }
        if player.get("Team").is_some_and(Value::is_null) {
            player["Team"] = json!(-1);
        }
    }
    if !(2..=9).contains(&list.len()) {
        return Err(format!("a map cannot have {} players", list.len().max(1) - 1));
    }
    let players: Vec<Player> = list
        .iter()
        .skip(1)
        .map(Player::deserialize)
        .collect::<Result<_, _>>()
        .map_err(|e| format!("player: {e}"))?;
    match players.iter().find(|p| !civs.contains_key(&p.civ)) {
        Some(player) => Err(format!("there is no people '{}'", player.civ)),
        None => Ok(players),
    }
}

/// All peoples by their code.
pub(crate) fn civs(root: &Path) -> Result<BTreeMap<String, Civ>, String> {
    let folder = root.join("simulation/data/civs");
    let files = std::fs::read_dir(&folder).map_err(|e| format!("{}: {e}", folder.display()))?;
    let mut civs = BTreeMap::new();
    for path in files.flatten().map(|f| f.path()) {
        let text = std::fs::read_to_string(&path).map_err(|e| format!("{}: {e}", path.display()))?;
        let civ: Value = serde_json::from_str(&text).map_err(|e| format!("{}: {e}", path.display()))?;
        let list = |key: &str| civ[key].as_array().into_iter().flatten();
        let start = list("StartEntities").map(|e| {
            (
                name(e["Template"].as_str().unwrap_or_default()),
                e["Count"].as_u64().unwrap_or(1) as usize,
            )
        });
        civs.insert(
            civ["Code"].as_str().unwrap_or_default().to_owned(),
            Civ {
                start: start.collect(),
                wall_sets: list("WallSets").filter_map(Value::as_str).map(str::to_owned).collect(),
                selectable: civ["SelectableInGameSetup"] == true,
            },
        );
    }
    Ok(civs)
}
