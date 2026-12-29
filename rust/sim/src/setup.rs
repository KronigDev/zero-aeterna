//! From a map and the settings of a match to a world that can be played.
use crate::arms::Stance;
use crate::fixed::{Fixed, Long, Vec2};
use crate::ground::Ground;
use crate::kinds::Kinds;
use crate::obstacles::Id;
use crate::players::Player;
use crate::random::Random;
use crate::rules::{PopulationCap, Rules, Victory};
use crate::scripts::Scripts;
use crate::world::{GAIA, World};
use data::map::Map;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashMap};
use std::path::Path;

#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "PascalCase")]
pub struct PlayerSettings {
    pub name: Option<String>,
    /// A people or "random".
    pub civ: Option<String>,
    pub color: Option<Color>,
    /// -1 means no team.
    pub team: Option<i32>,
    pub resources: Option<BTreeMap<String, f64>>,
    pub population_limit: Option<i32>,
    /// Name of the computer opponent, empty for people.
    #[serde(rename = "AI")]
    pub computer: Option<String>,
    #[serde(rename = "AIDiff")]
    pub difficulty: Option<i32>,
    #[serde(rename = "AIBehavior")]
    pub behaviour: Option<String>,
    pub removed: bool,
    pub starting_camera: Option<StartingCamera>,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Color {
    pub r: u8,
    pub g: u8,
    pub b: u8,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "PascalCase")]
pub struct StartingCamera {
    /// The place in the middle of the view.
    pub position: Point,
    pub rotation: Point,
    /// Distance of the camera, 0 for the usual one. Only maps from the own editor have it.
    pub zoom: f64,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Point {
    pub x: f64,
    pub y: f64,
    pub z: f64,
}

/// Everything that is chosen before a match, with the names of the original's files.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "PascalCase")]
pub struct Settings {
    pub name: String,
    pub description: String,
    pub preview: String,
    pub keywords: Vec<String>,
    /// The first entry is gaia only if it says so.
    pub player_data: Vec<Option<PlayerSettings>>,
    pub victory_conditions: Vec<String>,
    pub starting_resources: Option<f64>,
    pub population_cap: Option<i32>,
    /// "player", "team" or "world".
    pub population_cap_type: Option<String>,
    pub circular_map: bool,
    pub reveal_map: bool,
    #[serde(alias = "ExploredMap")]
    pub explore_map: bool,
    /// Allies share what they see from the beginning.
    pub ally_view: bool,
    pub lock_teams: bool,
    pub last_man_standing: bool,
    /// Minutes.
    pub ceasefire: f64,
    pub wonder_duration: Option<f64>,
    pub relic_duration: Option<f64>,
    pub relic_count: Option<u32>,
    pub regicide_garrison: bool,
    pub cheats_enabled: bool,
    pub disable_spies: bool,
    pub disable_treasures: bool,
    pub nomad: bool,
    pub default_stance: Option<String>,
    pub trigger_scripts: Vec<String>,
    pub trigger_difficulty: Option<i32>,
    #[serde(rename = "waterLevel")]
    pub water_level: Option<String>,
    /// Minutes until the water begins to rise.
    pub sea_level_rise_time: f64,
    /// Name of the flight that is shown in the beginning.
    pub opening: Option<String>,
    /// Soldiers of a defeated player go over to an ally.
    pub survivors: bool,
    pub seed: u32,
}

impl Settings {
    pub fn read(text: &str) -> Result<Self, String> {
        if text.is_empty() {
            return Ok(Self::default());
        }
        let mut value: serde_json::Value = serde_json::from_str(text).map_err(|e| e.to_string())?;
        whole_numbers(&mut value);
        // Some maps have an empty text instead of a player.
        if let Some(list) = value.get_mut("PlayerData").and_then(|v| v.as_array_mut()) {
            list.iter_mut().filter(|p| !p.is_object()).for_each(|p| *p = serde_json::Value::Null);
        }
        let mut settings: Self = serde_json::from_value(value).map_err(|e| e.to_string())?;
        if settings.player_data.first().is_none_or(|p| p.as_ref().is_some_and(|p| p.civ.as_deref() != Some("gaia"))) {
            settings.player_data.insert(0, None);
        }
        Ok(settings)
    }

    fn rules(&self) -> Rules {
        let seconds = |minutes: Option<f64>| (minutes.unwrap_or(1.0).max(0.0) * 60.0).round() as u32;
        Rules {
            victory: self.victory_conditions.iter().filter_map(|v| serde_json::from_value::<Victory>(v.clone().into()).ok()).collect(),
            allied_victory: self.lock_teams || !self.last_man_standing,
            wonder_seconds: seconds(self.wonder_duration),
            relic_seconds: seconds(self.relic_duration),
            relic_count: self.relic_count.unwrap_or(1),
            regicide_garrison: self.regicide_garrison,
            ceasefire_seconds: (self.ceasefire.max(0.0) * 60.0).round() as u32,
            cheats: self.cheats_enabled,
            population: match self.population_cap_type.as_deref() {
                Some("team") => PopulationCap::Team,
                Some("world") => PopulationCap::World,
                _ => PopulationCap::Player,
            },
            population_cap: self.population_cap.filter(|c| *c > 0).unwrap_or(300),
            survivors: self.survivors,
        }
    }
}

/// What the files of a people say about the beginning of a match.
#[derive(Clone, Debug, Default, Deserialize)]
#[serde(default, rename_all = "PascalCase")]
struct People {
    skirmish_replacements: BTreeMap<String, String>,
    selectable_in_game_setup: bool,
}

#[derive(Deserialize)]
#[serde(rename_all = "PascalCase")]
struct Defaults {
    player_data: Vec<PlayerSettings>,
}

/// Whoever writes the settings may know no difference between 3 and 3.0.
fn whole_numbers(value: &mut serde_json::Value) {
    use serde_json::Value;
    match value {
        Value::Array(list) => list.iter_mut().for_each(whole_numbers),
        Value::Object(map) => map.values_mut().for_each(whole_numbers),
        Value::Number(number) if number.as_i64().is_none() => {
            if let Some(whole) = number.as_f64().filter(|n| n.fract() == 0.0 && n.abs() < 1e15) {
                *value = Value::from(whole as i64);
            }
        }
        _ => {}
    }
}

/// What every people puts in the place of stand-ins on maps for several peoples.
pub fn stand_ins(root: &Path) -> Result<Vec<(String, BTreeMap<String, String>)>, String> {
    peoples(root)?.into_iter().map(|civ| Ok((civ.clone(), read_json::<People>(&root.join(format!("data/civs/{civ}.json")))?.skirmish_replacements))).collect()
}

fn read_json<T: serde::de::DeserializeOwned>(path: &Path) -> Result<T, String> {
    let text = std::fs::read_to_string(path).map_err(|e| format!("{}: {e}", path.display()))?;
    serde_json::from_str(&text).map_err(|e| format!("{}: {e}", path.display()))
}

/// All peoples that can be chosen.
pub fn peoples(root: &Path) -> Result<Vec<String>, String> {
    let folder = root.join("data/civs");
    let mut names: Vec<String> = std::fs::read_dir(&folder).map_err(|e| format!("{}: {e}", folder.display()))?.flatten().filter_map(|e| Some(e.path().file_stem()?.to_str()?.to_owned())).collect();
    names.sort_unstable();
    names.retain(|n| read_json::<People>(&folder.join(format!("{n}.json"))).is_ok_and(|p| p.selectable_in_game_setup));
    Ok(names)
}

/// A match ready to be played.
pub struct Match {
    pub world: World,
    /// What could not be placed, for the makers of maps.
    pub problems: Vec<String>,
}

/// `root` is the folder of the simulation with `templates` and `data`.
pub fn start(root: &Path, map: &Map, settings: &Settings) -> Result<Match, String> {
    let mut random = Random::new(u64::from(settings.seed));
    let players = players(root, map, settings, &mut random)?;
    let water = map.environment.get("Water/WaterBody/Height").map_or(Fixed::ZERO, |n| Fixed(n.number()));
    let ground = Ground::new(map.size, map.heights.clone(), water, settings.circular_map);
    let mut world = World::new(Kinds::new(root)?, ground, players);
    world.rules = settings.rules();
    world.random = random;
    for (player, chosen) in settings.player_data.iter().enumerate().skip(1) {
        if let Some(limit) = chosen.as_ref().and_then(|p| p.population_limit) {
            world.players[player].own_population_cap = Some(limit);
        }
    }
    world.share_population();
    world.scripts = Scripts::new(settings);
    world.scripts.flights = map.flights.iter().map(|f| (f.name.clone(), (f64::from(f.points.iter().map(|p| p.wait).sum::<f32>()) / f64::from(f.speed.max(0.01)) * 1e6) as u64)).collect();
    let mut game = Match { world, problems: Vec::new() };
    game.place(root, map, settings)?;
    let world = &mut game.world;
    if let Some(stance) = settings.default_stance.as_deref().and_then(Stance::read) {
        world.ids().for_each(|id| world.set_stance_of(id, stance));
    }
    world.update_ground();
    if settings.ally_view {
        (1..world.players.len() as u8).for_each(|p| world.learn(p, "unlock_shared_los"));
    }
    world.begin();
    world.race.is_unchecked = true;
    world.explore_territories();
    if settings.explore_map {
        world.explore_all();
    }
    if settings.reveal_map {
        world.sight.eyes.iter_mut().for_each(|e| e.all = true);
    }
    for (player, chosen) in settings.player_data.iter().enumerate().skip(1) {
        if chosen.as_ref().is_some_and(|p| p.removed) {
            game.world.defeat(player as u8, "");
        }
    }
    game.world.begin_scripts(settings);
    game.world.events.clear();
    Ok(game)
}

fn players(root: &Path, map: &Map, settings: &Settings, random: &mut Random) -> Result<Vec<Player>, String> {
    let defaults: Defaults = read_json(&root.join("data/settings/player_defaults.json"))?;
    let choices = peoples(root)?;
    // A map without any settings has as many players as its objects need.
    let count = if settings.player_data.len() > 1 { settings.player_data.len() } else { map.objects.iter().map(|o| usize::from(o.player) + 1).max().unwrap_or(1).max(2) };
    let mut players = Vec::new();
    for number in 0..count {
        let own = settings.player_data.get(number).cloned().flatten().unwrap_or_default();
        let usual = defaults.player_data.get(number).cloned().unwrap_or_default();
        let mut civ = if number == 0 { "gaia".to_owned() } else { own.civ.or(usual.civ).unwrap_or_else(|| "athen".to_owned()) };
        if civ == "random" {
            civ.clone_from(&choices[random.whole(0, choices.len() as u32 - 1) as usize]);
        }
        let mut player = Player::new(&own.name.or(usual.name).unwrap_or_else(|| format!("Player {number}")), &civ);
        let color = own.color.or(usual.color).unwrap_or_default();
        player.color = [color.r, color.g, color.b];
        player.team = own.team.or(usual.team).and_then(|t| u8::try_from(t).ok());
        player.team_locked = settings.lock_teams;
        player.is_computer = own.computer.is_some_and(|name| !name.is_empty());
        player.difficulty = player.is_computer.then(|| own.difficulty.map_or(3, |d| d.clamp(0, 5) as u8));
        let amount = |value: f64| Long::from(Fixed((value * 65536.0).round() as i32));
        if let Some(resources) = own.resources.or(if settings.starting_resources.is_none() { usual.resources } else { None }) {
            for (name, value) in resources {
                if let Some(at) = crate::kind::RESOURCES.iter().position(|r| *r == name) {
                    player.resources[at] = amount(value);
                }
            }
        } else if let Some(value) = settings.starting_resources {
            player.resources = [amount(value); 4];
        }
        if settings.disable_spies {
            player.disabled_technologies.insert("unlock_spies".to_owned());
            player.disabled_kinds.insert("special/spy".to_owned());
        }
        players.push(player);
    }
    Ok(players)
}

/// Put something into the match. The number that it has on the map decides how it looks. In the match it gets a new one,
/// because maps have large gaps between their numbers and every turn walks through the list of all objects.
fn add(world: &mut World, object: &data::map::Object, name: &str, owner: u8, place: Vec2) -> Result<Id, String> {
    let id = world.add(name, owner, place, Fixed(object.angle))?;
    if object.id > 0 {
        world.object_mut(id).unwrap().looks = object.id;
    }
    Ok(id)
}

impl Match {
    fn place(&mut self, root: &Path, map: &Map, settings: &Settings) -> Result<(), String> {
        let world = &mut self.world;
        let mut peoples: HashMap<String, People> = HashMap::new();
        for player in &world.players {
            if !peoples.contains_key(&player.civ) {
                // Gaia is not a people with a file.
                let people = if player.civ == "gaia" { People::default() } else { read_json(&root.join(format!("data/civs/{}.json", player.civ)))? };
                peoples.insert(player.civ.clone(), people);
            }
        }
        let mut numbers: HashMap<u32, Id> = HashMap::new();
        for object in &map.objects {
            if object.template.starts_with("actor|") {
                continue; // Only something to look at.
            }
            let owner = if usize::from(object.player) < world.players.len() { object.player } else { GAIA };
            let place = Vec2::new(Fixed(object.x), Fixed(object.z));
            if object.template.starts_with("trigger/") {
                world.scripts.points.push((object.template.clone(), owner, place));
                continue;
            }
            let civ = &world.players[owner as usize].civ;
            let name = match world.kinds.replacement(&object.template, civ, &peoples[civ].skirmish_replacements) {
                Some(name) => name,
                None => continue,
            };
            match add(world, object, &name, owner, place) {
                Ok(id) => {
                    if settings.disable_treasures && world.object(id).unwrap().kind.arms.treasure.is_some() {
                        world.remove(id);
                    } else {
                        numbers.insert(object.id, id);
                    }
                }
                // A people may lack something that others have.
                Err(_) if name != object.template => {}
                Err(e) => self.problems.push(format!("object {}: {e}", object.id)),
            }
        }
        for object in &map.objects {
            let Some(&id) = numbers.get(&object.id) else { continue };
            // Numbers of walls may belong to pieces that are no longer there.
            let group = |n: u32| if n == 0 { 0 } else { numbers.get(&n).copied().unwrap_or(n | 1 << 31) };
            world.object_mut(id).unwrap().groups = object.groups.map(group);
            for guest in object.garrison.iter().filter_map(|g| numbers.get(g)) {
                if !world.garrison(*guest, id) {
                    self.problems.push(format!("object {}: no room for {guest}", object.id));
                }
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn settings_may_be_written_with_or_without_decimals() {
        let settings = Settings::read(r#"{"PlayerData":[{"Civ":"athen","Color":{"r":21.0,"g":55,"b":149.0},"Team":-1.0}],"Seed":7.0,"Ceasefire":2.5}"#).unwrap();
        let player = settings.player_data[1].clone().unwrap();
        assert_eq!((player.color, player.team), (Some(Color { r: 21, g: 55, b: 149 }), Some(-1)));
        assert_eq!((settings.seed, settings.ceasefire), (7, 2.5));
        assert!(settings.player_data[0].is_none());
    }
}
