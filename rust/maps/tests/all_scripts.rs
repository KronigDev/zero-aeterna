//! Every random map can be created and played: `cargo test --release -p maps`.
mod common;
use common::{about, check_all, choices, create, request};
use serde_json::json;

/// Requests for every script with the same size and number of players.
fn every(size: usize, players: usize, number: usize) -> Vec<maps::Request> {
    maps::scripts().map(|script| request(script, size, players, number)).collect()
}

#[test]
fn tiny_maps_for_two() {
    check_all(every(128, 2, 0));
}

#[test]
fn small_maps_for_three() {
    check_all(every(192, 3, 1));
}

#[test]
fn small_maps_without_centres() {
    let mut requests = every(192, 4, 2);
    requests.iter_mut().for_each(|r| r.settings["Nomad"] = true.into());
    check_all(requests);
}

#[test]
fn every_biome() {
    let maps_and_biomes = maps::scripts().flat_map(|script| {
        let count = choices(script)
            .into_iter()
            .find(|(key, _)| *key == "Biome")
            .map_or(0, |(_, all)| all.len());
        (0..count).map(move |number| (script, number))
    });
    let mut left: Vec<String> = Vec::new();
    // Every biome once, on the maps that have the fewest of them.
    let mut chosen: Vec<maps::Request> = maps_and_biomes.map(|(script, number)| request(script, 128, 2, number)).collect();
    chosen.sort_by_key(|r| choices(&r.script)[0].1.len());
    chosen.retain(|r| {
        let biome = r.settings["Biome"].as_str().unwrap().to_owned();
        let is_new = !left.contains(&biome);
        left.push(biome);
        is_new
    });
    assert!(chosen.len() > 15);
    check_all(chosen);
}

#[test]
fn every_landscape() {
    let numbers = 0..choices("unknown").into_iter().find(|(key, _)| *key == "Landscape").unwrap().1.len();
    check_all(numbers.map(|number| request("unknown", 128, 3, number)).collect());
}

#[test]
fn two_nomads_can_cross_the_mountains() {
    let mut request = request("unknown", 192, 2, 0);
    (request.settings["Landscape"], request.settings["Nomad"]) = ("Passes".into(), true.into());
    let map = create(&request).unwrap();
    // Both passages go straight from one half to the other and cross the mountains at this distance from the middle.
    let distance = 0.35 * 192.0 * (std::f64::consts::PI / 6.0).cos();
    let height = |degree: i32| {
        let (sin, cos) = f64::from(degree).to_radians().sin_cos();
        let (x, z) = ((96.0 + distance * cos) as usize, (96.0 + distance * sin) as usize);
        f64::from(map.heights[z * 193 + x]) / f64::from(data::map::HEIGHT_STEPS) - 20.0
    };
    let steep = (0..360).filter(|degree| height(*degree) > 14.0).count();
    println!("{steep} of 360 places are in the mountains");
    assert!(steep < 5);
}

#[test]
fn the_same_request_gives_the_same_map() {
    for script in ["mainland", "danubius", "hellas", "unknown", "ambush"] {
        let request = request(script, 128, 2, 5);
        assert_eq!(
            create(&request).unwrap().to_bytes(),
            create(&request).unwrap().to_bytes(),
            "{script}"
        );
    }
}

#[test]
fn open_choices_are_made() {
    let mut request = request("unknown", 128, 2, 0);
    request.settings =
        json!({ "PlayerData": [null, { "Civ": "random" }, { "Civ": "random", "Team": null }], "Biome": "random", "Landscape": "random" });
    let settings: serde_json::Value = serde_json::from_str(&create(&request).unwrap().settings).unwrap();
    for (key, values) in choices("unknown").iter().filter(|(_, values)| !values.is_empty()) {
        assert!(values.iter().any(|v| settings[*key] == v.as_str()), "{key} is {}", settings[*key]);
    }
    assert!(settings["PlayerData"][1]["Civ"] != "random" && settings["PlayerData"][2]["Team"] == -1);
    assert!(settings["SupportedBiomes"].is_null() && settings["Name"] == about("unknown")["Name"]);
}

#[test]
fn wrong_requests_are_refused() {
    let wrong = |change: fn(&mut maps::Request)| {
        let mut request = request("mainland", 128, 2, 0);
        change(&mut request);
        create(&request).unwrap_err()
    };
    assert!(wrong(|r| r.script = "nowhere".into()).contains("nowhere"));
    assert!(wrong(|r| r.settings["Biome"] = "generic/moon".into()).contains("generic/moon"));
    assert!(wrong(|r| r.settings["PlayerData"][1]["Civ"] = "mars".into()).contains("mars"));
    assert!(wrong(|r| r.settings["PlayerData"] = json!([null])).contains("players"));
}

/// Takes some minutes: `cargo test --release -p maps -- --ignored`.
#[test]
#[ignore = "takes some minutes"]
fn all_sizes_and_choices() {
    let cases = [
        (128, 2),
        (128, 4),
        (192, 2),
        (192, 5),
        (256, 3),
        (256, 8),
        (320, 6),
        (320, 8),
        (384, 7),
        (448, 8),
        (512, 2),
        (512, 8),
    ];
    let requests = cases.into_iter().enumerate().flat_map(|(i, (size, players))| {
        let mut requests = every(size, players, i + 3);
        requests.iter_mut().for_each(|r| r.settings["Nomad"] = (i % 5 == 4).into());
        requests
    });
    check_all(requests.collect());
}

/// Takes some minutes: `cargo test --release -p maps -- --ignored`.
#[test]
#[ignore = "takes some minutes"]
fn all_maps_with_all_of_their_choices() {
    let most = |script: &str| choices(script).iter().map(|(_, values)| values.len()).max().unwrap_or(0).max(4);
    check_all(
        maps::scripts()
            .flat_map(|script| (0..most(script)).map(move |number| request(script, 192, 4, number + 20)))
            .collect(),
    );
}
