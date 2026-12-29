//! Looks at a finished map from all sides.
use data::map::{Map, TILE};
use data::templates::Templates;
use maps::Request;
use rayon::prelude::*;
use serde_json::{Value, json};
use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::LazyLock;

static KNOWN: LazyLock<Known> = LazyLock::new(|| {
    let grounds = std::fs::read_to_string(folder("game/world/ground/grounds.json")).unwrap();
    let grounds: serde_json::Map<String, Value> = serde_json::from_str(&grounds).unwrap();
    let templates = Templates::new(folder("data/simulation/templates"));
    Known {
        grounds: grounds.into_iter().map(|(name, _)| name).collect(),
        templates: templates.names().unwrap().into_iter().collect(),
    }
});

struct Known {
    grounds: BTreeSet<String>,
    templates: BTreeSet<String>,
}

fn folder(path: &str) -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../..").join(path)
}

/// What the file of a map says about it.
pub fn about(script: &str) -> Value {
    let text = std::fs::read_to_string(folder("data/maps/random").join(format!("{script}.json"))).unwrap();
    serde_json::from_str::<Value>(&text).unwrap()["settings"].take()
}

/// All values that a setting can have on a map.
pub fn choices(script: &str) -> Vec<(&'static str, Vec<String>)> {
    let about = about(script);
    let list = |value: &Value| value.as_array().cloned().unwrap_or_default();
    let texts = |values: Vec<Value>, key: &str| -> Vec<String> {
        values
            .iter()
            .filter_map(|v| if key.is_empty() { v.as_str() } else { v[key].as_str() })
            .map(str::to_owned)
            .collect()
    };
    let biomes = match about["SupportedBiomes"].as_str() {
        Some(prefix) => all_biomes().into_iter().filter(|b| b.starts_with(prefix)).collect(),
        None => texts(list(&about["SupportedBiomes"]), ""),
    };
    let landscapes = list(&about["Landscapes"]).iter().flat_map(|group| list(&group["Items"])).collect();
    vec![
        ("Biome", biomes),
        ("PlayerPlacement", texts(list(&about["PlayerPlacements"]), "")),
        ("Landscape", texts(landscapes, "Id")),
        ("Daytime", texts(list(&about["Daytime"]), "Id")),
        ("waterLevel", texts(list(&about["WaterLevels"]), "Name")),
    ]
}

fn all_biomes() -> Vec<String> {
    let root = folder("data/maps/random/biomes");
    let mut found = Vec::new();
    for group in std::fs::read_dir(&root).unwrap().flatten().filter(|e| e.path().is_dir()) {
        for file in std::fs::read_dir(group.path()).unwrap().flatten() {
            let file = file.file_name().to_string_lossy().into_owned();
            found.extend(
                file.strip_suffix(".json")
                    .map(|name| format!("{}/{name}", group.file_name().to_string_lossy())),
            );
        }
    }
    found.sort();
    found
}

/// A request in which every number leads to another people, another way to form teams and other choices of the map.
pub fn request(script: &str, size: usize, players: usize, number: usize) -> Request {
    const PEOPLES: [&str; 15] = [
        "athen", "brit", "cart", "gaul", "germ", "han", "iber", "kush", "mace", "maur", "pers", "ptol", "rome", "sele", "spart",
    ];
    let team = |player: usize| match number % 4 {
        0 => -1,
        1 => (player % 2) as i32,
        2 => (player / 2) as i32 - 1,
        _ => i32::from(player > players / 2),
    };
    let own = |player: usize| json!({ "Civ": PEOPLES[(player * 7 + number) % PEOPLES.len()], "Team": team(player) });
    let list: Vec<Value> = std::iter::once(Value::Null).chain((0..players).map(own)).collect();
    let mut settings = json!({ "PlayerData": list, "StartingResources": 300, "TriggerDifficulty": number % 5 + 1 });
    for (key, values) in choices(script) {
        if let Some(value) = values.get(number % values.len().max(1)) {
            settings[key] = value.as_str().into();
        }
    }
    Request {
        script: script.to_owned(),
        size,
        seed: number as u32,
        settings,
    }
}

pub fn create(request: &Request) -> Result<Map, String> {
    maps::generate(&folder("data"), request, &|_, _| {})
}

/// Creates the map and says what is wrong with it.
pub fn check(request: &Request) -> Result<(), String> {
    let map = create(request)?;
    let ensure = |good: bool, what: &dyn Fn() -> String| if good { Ok(()) } else { Err(what()) };
    let settings: Value = serde_json::from_str(&map.settings).map_err(|e| e.to_string())?;
    let players = request.settings["PlayerData"].as_array().unwrap().len();
    let tiles = request.size * request.size;
    ensure(
        map.size == request.size && map.tiles.len() == tiles && map.priorities.len() == tiles,
        &|| "wrong size".into(),
    )?;
    ensure(map.heights.len() == (request.size + 1).pow(2), &|| "wrong number of heights".into())?;
    ensure(settings["PlayerData"].as_array().is_some_and(|p| p.len() == players), &|| {
        "wrong players".into()
    })?;
    ensure(settings["Size"] == request.size && settings["Seed"] == request.seed, &|| {
        "the settings are not those of the match".into()
    })?;
    if let Some(unknown) = map.textures.iter().find(|t| !KNOWN.grounds.contains(*t)) {
        return Err(format!("no ground {unknown}"));
    }
    let half = request.size as f64 * f64::from(TILE) / 2.0;
    for object in &map.objects {
        let what = || {
            format!(
                "{} of player {} at {} {}",
                object.template,
                object.player,
                object.x >> 16,
                object.z >> 16
            )
        };
        let template = object.template.rsplit('|').next().unwrap();
        ensure(object.template.starts_with("actor|") || KNOWN.templates.contains(template), &|| {
            format!("no template {}", object.template)
        })?;
        ensure(usize::from(object.player) < players, &|| format!("no player for {}", what()))?;
        let from_middle = |v: i32| (f64::from(v) / 65536.0 - half).abs();
        let (x, z) = (from_middle(object.x), from_middle(object.z));
        // Some maps have plants and stones in the dark around round maps.
        let is_round = settings["CircularMap"] == true && !object.template.starts_with("actor|");
        let away = if is_round { x.hypot(z) } else { x.max(z) };
        ensure(away <= half, &|| format!("outside of the map: {}", what()))?;
    }
    begins(&map, request)
}

/// The match can be played and everybody has what they need for it.
fn begins(map: &Map, request: &Request) -> Result<(), String> {
    let settings = sim::setup::Settings::read(&map.settings)?;
    let game = sim::setup::start(&folder("data/simulation"), map, &settings)?;
    if let Some(problem) = game.problems.first() {
        return Err(format!("{} problems: {problem}", game.problems.len()));
    }
    if request.script == "wall_demo" {
        return Ok(()); // Only walls to look at.
    }
    let centers_wanted = usize::from(request.settings["Nomad"] != true);
    for player in 1..game.world.players.len() as u8 {
        let own: Vec<_> = game.world.objects.iter().flatten().filter(|o| o.owner == player).collect();
        let centers = own.iter().filter(|o| o.kind.name.ends_with("/civil_centre")).count();
        let units = own.iter().filter(|o| o.kind.name.starts_with("units/")).count();
        if centers < centers_wanted || units < 2 {
            return Err(format!("player {player} has {centers} centres and {units} units"));
        }
    }
    Ok(())
}

/// Checks all of the requests and tells everything that is wrong.
pub fn check_all(requests: Vec<Request>) {
    let wrong: Vec<String> = requests
        .par_iter()
        .filter_map(|request| {
            let result = std::panic::catch_unwind(|| check(request)).unwrap_or_else(|_| Err("panic".to_owned()));
            let Request {
                script,
                size,
                seed,
                settings,
            } = request;
            let players = settings["PlayerData"].as_array().unwrap().len() - 1;
            result
                .err()
                .map(|e| format!("{script} with {size} tiles, {players} players and seed {seed}: {e}\n    {settings}"))
        })
        .collect();
    assert!(
        wrong.is_empty(),
        "{} of {} maps are wrong:\n{}",
        wrong.len(),
        requests.len(),
        wrong.join("\n")
    );
}
