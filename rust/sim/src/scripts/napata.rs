//! Jebel Barkal: the Kushite city of Napata is patrolled by its infantry and attacks the players from all its buildings,
//! more and more strongly. Whoever destroys the buildings has fewer attackers to fear.
use super::troops::{Part, Wanted, compose, hunt};
use super::{ALL, minutes};
use crate::commands::Duty;
use crate::fixed::Vec2;
use crate::ground::TILE;
use crate::obstacles::Id;
use crate::world::{Event, GAIA, World};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

const MOST_ATTACKERS: usize = 8 * 150;
const FORMATIONS: [&str; 2] = ["special/formations/line_closed", "special/formations/box"];
const PATROL_HOMES: &str = "Wonder Temple CivCentre Fortress Barracks Embassy";
const ATTACK_HOMES: &str = "Wonder Fortress Temple CivCentre Stable Barracks Embassy ElephantStable";
const PATROL_POINTS: usize = 6;
const PEOPLE: &str = "Unit+!Ship";

const TROOPS: [(&str, &str); 16] = [
    ("heroes", "Hero"),
    ("champions", "Champion+!Elephant"),
    ("elephants", "Champion+Elephant"),
    ("champion_infantry", "Champion+Infantry"),
    ("champion_infantry_melee", "Champion+Infantry+Melee"),
    ("champion_infantry_ranged", "Champion+Infantry+Ranged"),
    ("champion_cavalry", "Champion+Cavalry"),
    ("champion_cavalry_melee", "Champion+Cavalry+Melee"),
    ("soldiers", "CitizenSoldier"),
    ("infantry", "CitizenSoldier+Infantry"),
    ("infantry_melee", "CitizenSoldier+Infantry+Melee"),
    ("infantry_ranged", "CitizenSoldier+Infantry+Ranged"),
    ("cavalry", "CitizenSoldier+Cavalry"),
    ("cavalry_melee", "CitizenSoldier+Cavalry+Melee"),
    ("healers", "Healer"),
    ("civilians", "Civilian"),
];

/// Buildings that send attackers, the strongest first.
const SOURCES: [&str; 7] = ["Wonder", "Fortress", "Temple", "CivCentre", "Stable", "Barracks Embassy", "ElephantStable Wonder"];

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Napata {
    difficulty: f64,
    names: BTreeMap<String, Vec<String>>,
    heroes: Vec<Id>,
    patrols: Vec<Vec<Id>>,
    attackers: Vec<Id>,
    patrol_homes: Vec<Id>,
    attack_homes: Vec<Id>,
    homes_at_first: usize,
    next_patrols: Option<u64>,
    next_attack: u64,
}

/// From `first` at the beginning to `later` after an hour and beyond.
fn over_time(now: f64, first: f64, later: f64) -> f64 {
    first + (later - first) * (now / 60.0).min(1.0)
}

impl Napata {
    pub fn new(world: &mut World, difficulty: f64) -> Self {
        let nomads = world.of_all_players("CivCentre").is_empty();
        let wanted = Wanted { rank: Some("Basic"), without_barracks: true, pack: None };
        let names: BTreeMap<String, Vec<String>> = TROOPS.iter().map(|(name, classes)| ((*name).to_owned(), world.names_of(classes, "kush", wanted))).collect();
        let own: Vec<Id> = world.objects.iter().flatten().filter(|o| o.owner == GAIA).map(|o| o.id).collect();
        let (patrol_homes, attack_homes) = (world.matching(&own, PATROL_HOMES), world.matching(&own, ATTACK_HOMES));
        let healers = world.matching(&own, "Healer");
        world.scripts.rites.extend(healers);
        let humans = world.matching(&own, "Human");
        world.make_defensive(&humans);
        let of = |list: &[&str]| list.iter().flat_map(|n| names[*n].clone()).collect::<Vec<String>>();
        for (classes, troops, share) in [
            ("Wonder Temple CivCentre Fortress", of(&["champions"]), 1.0),
            ("Barracks Embassy", of(&["infantry", "champion_infantry"]), 1.0),
            ("Tower", of(&["champion_infantry"]), 1.0),
            ("ElephantStable", of(&["elephants"]), 1.0),
            ("Stable", of(&["cavalry", "champion_cavalry"]), 1.0),
            ("House", of(&["civilians", "healers"]), 0.5),
            ("WallTower", of(&["champion_infantry_ranged"]), if difficulty > 3.0 { 1.0 } else { 0.0 }),
        ] {
            world.fill_buildings(GAIA, classes, &troops, share);
        }
        world.man_walls(GAIA, "WallLong WallMedium WallShort", &names[if difficulty > 3.0 { "champion_infantry_ranged" } else { "infantry_ranged" }], (difficulty - 2.0) / 3.0);
        let first_patrols = if nomads { 7.0 - difficulty } else { 0.0 };
        let mut napata = Self { difficulty, names, heroes: Vec::new(), patrols: Vec::new(), attackers: Vec::new(), patrol_homes, homes_at_first: attack_homes.len(), attack_homes, next_patrols: Some(minutes(first_patrols)), next_attack: 0 };
        let first_attack = napata.pause(world, 0.0) + 2.0 * (3.0 - difficulty).max(0.0) + if nomads { 9.0 - difficulty } else { 0.0 };
        napata.plan_attack(world, first_attack);
        napata
    }

    fn pause(&self, world: &mut World, now: f64) -> f64 {
        world.random.from_to(5.0, 7.0) + now / self.difficulty / 10.0
    }

    fn plan_attack(&mut self, world: &mut World, delay: f64) {
        self.next_attack = world.time + minutes(delay);
        world.announce("Napata will attack in %(time)s!", minutes(delay), true);
    }

    pub fn step(&mut self, world: &mut World) {
        let ours = |id: &Id| world.object(*id).is_some_and(|o| o.owner == GAIA);
        for list in [&mut self.heroes, &mut self.attackers, &mut self.patrol_homes, &mut self.attack_homes].into_iter().chain(&mut self.patrols) {
            list.retain(ours);
        }
        self.patrols.retain(|p| !p.is_empty());
        if self.next_patrols.is_some_and(|next| world.time >= next) {
            self.next_patrols = self.send_patrols(world);
        }
        if world.time >= self.next_attack {
            self.attack(world);
        }
    }

    fn part(&self, name: &str, weight: f64) -> Part {
        Part::weighted(&self.names[name], weight)
    }

    fn spawn(&mut self, world: &mut World, home: Id, troop: Vec<(String, usize)>) -> Vec<Id> {
        let mut all = Vec::new();
        for (name, count) in troop {
            let new = world.spawn_around(home, &name, count);
            if self.names["heroes"].contains(&name) {
                self.heroes.extend(new.first());
            }
            all.extend(new);
        }
        all
    }

    /// Replace groups in the streets that were wiped out.
    fn send_patrols(&mut self, world: &mut World) -> Option<u64> {
        if self.patrol_homes.is_empty() {
            return None;
        }
        let (now, tiles) = (world.minutes(), f64::from(world.ground.side() / TILE));
        let most = if tiles > 192.0 { over_time(now, 3.0, 3.0 + 7.0 * (tiles - 128.0) / 384.0) } else { 0.0 };
        for _ in 0..(most.max(0.0) - self.patrols.len() as f64).floor().max(0.0) as usize {
            let home = *world.random.pick(&self.patrol_homes).unwrap();
            let parts = [self.part("champion_infantry_melee", over_time(now, 0.0, 2.0)), self.part("champion_infantry_ranged", over_time(now, 0.0, 3.0)), self.part("infantry_melee", over_time(now, 2.0, 0.0)), self.part("infantry_ranged", over_time(now, 3.0, 0.0))];
            let troop = compose(&mut world.random, &parts, over_time(now, 10.0, 45.0).min(20.0).ceil() as usize);
            let group = self.spawn(world, home, troop);
            world.make_defensive(&group);
            let formation = *world.random.pick(&FORMATIONS).unwrap();
            world.line_up(&group, formation);
            let mut path = world.scripts.places_of("A");
            world.random.shuffle(&mut path);
            for place in path {
                world.send(&group, Duty::Patrol(place, hunt(PEOPLE)), true);
            }
            self.patrols.push(group);
        }
        Some(world.time + minutes(over_time(now, 5.0, 3.0)))
    }

    /// How many a building sends and who they are.
    fn troop(&self, world: &mut World, source: &str, now: f64) -> (f64, Vec<Part>) {
        // Every hero exists only once.
        let free: Vec<String> = self.names["heroes"].iter().filter(|n| !self.heroes.iter().any(|h| world.object(*h).is_some_and(|o| o.kind.name == **n))).cloned().collect();
        let mut hero = |later: f64| Part::fixed(&free, usize::from(world.random.fraction() < over_time(now, -0.5, later)));
        let (rising, falling) = (over_time(now, 0.0, 1.0), over_time(now, 1.0, 0.0));
        match source {
            "Wonder" => {
                let hero = hero(2.0);
                let healers = world.random.from_to(0.0, 0.1);
                (over_time(now, 0.0, 85.0), vec![hero, self.part("healers", healers), self.part("champions", over_time(now, 0.0, 0.6)), self.part("champion_infantry_ranged", over_time(now, 0.0, 0.4)), self.part("soldiers", falling), self.part("infantry_ranged", falling)])
            }
            "Fortress" => (over_time(now, 0.0, 45.0), vec![hero(1.5), self.part("champions", rising), self.part("soldiers", falling)]),
            "Temple" => {
                let hero = hero(1.0);
                let healers = world.random.from_to(0.05, 0.2);
                (over_time(now, -30.0, 90.0).min(45.0), vec![hero, self.part("champion_infantry_melee", 0.5), self.part("champion_infantry_ranged", 0.5), self.part("healers", healers)])
            }
            "CivCentre" => (over_time(now, 0.0, 80.0).min(40.0), vec![hero(0.5), self.part("champion_infantry", rising), self.part("soldiers", falling)]),
            "Stable" => (over_time(now, 0.0, 80.0).min(30.0), vec![self.part("cavalry_melee", over_time(now, 2.0, 0.0)), self.part("champion_cavalry_melee", rising)]),
            "Barracks Embassy" => (over_time(now, 0.0, 70.0).min(35.0), vec![self.part("infantry", 1.0)]),
            _ => (over_time(now, 1.0, 14.0), vec![self.part("elephants", 1.0)]),
        }
    }

    fn attack(&mut self, world: &mut World) {
        let now = world.minutes();
        let pause = self.pause(world, now);
        self.plan_attack(world, pause);
        let players = world.active();
        let size = players.len() as f64 / self.homes_at_first.max(1) as f64 * self.difficulty * 0.85;
        let points = world.scripts.places_of("B");
        let mut total = 0;
        for source in SOURCES {
            let elephants = source.starts_with("Elephant");
            let prey = |world: &mut World| if !elephants { PEOPLE } else if world.random.whole(0, 1) == 0 { "Defensive SiegeEngine Monument Wonder" } else { "Structure" };
            let wanted = prey(world);
            let all = world.of_all_players(wanted);
            let mut targets: Vec<Vec2> = Vec::new();
            for player in &players {
                let mut theirs: Vec<Id> = all.iter().copied().filter(|id| world.object(*id).unwrap().owner == *player).collect();
                world.random.shuffle(&mut theirs);
                targets.extend(theirs.into_iter().take(10).filter_map(|id| world.place_in_world(id)));
            }
            if targets.is_empty() {
                continue;
            }
            for home in world.matching(&self.attack_homes, source) {
                let (count, parts) = self.troop(world, source, now);
                let count = (count * size).min(MOST_ATTACKERS.saturating_sub(self.attackers.len()) as f64).max(0.0);
                let count = count.floor() as usize + usize::from(world.random.fraction() < count.fract());
                if count == 0 {
                    continue;
                }
                let troop = compose(&mut world.random, &parts, count);
                total += count;
                let group = self.spawn(world, home, troop);
                self.attackers.extend(&group);
                // Elephants go on their own.
                let groups: Vec<Vec<Id>> = if elephants { group.iter().map(|id| vec![*id]).collect() } else { vec![group] };
                for group in groups {
                    if !elephants {
                        let formation = *world.random.pick(&FORMATIONS).unwrap();
                        world.line_up(&group, formation);
                    }
                    for stop in 0..PATROL_POINTS {
                        let Some(place) = world.random.pick(if stop == 0 { &targets } else { &points }).copied() else { continue };
                        let wanted = prey(world);
                        world.send(&group, Duty::Patrol(place, hunt(wanted)), true);
                    }
                }
            }
        }
        if total > 0 {
            world.events.push(Event::Told(ALL, "Napata is attacking!", 0));
        }
    }
}
