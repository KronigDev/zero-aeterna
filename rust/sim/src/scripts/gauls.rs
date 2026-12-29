//! Danubius: Gallic ships roam the river and land troops, and the Gallic towns on both banks send out attackers.
use super::minutes;
use super::troops::{Part, Wanted, compose, hunt};
use crate::commands::Duty;
use crate::fixed::Vec2;
use crate::obstacles::Id;
use crate::world::{GAIA, World};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

/// What ships, engines and soldiers look for.
const SHIP_PREY: &str = "Warship";
const ENGINE_PREY: &str = "Defensive";
const SOLDIER_PREY: &str = "Unit+!Ship";
const LANDING_DISTANCE: i32 = 50;
const PATROLS: usize = 5;
const FORMATIONS: [&str; 4] = ["special/formations/box", "special/formations/battle_line", "special/formations/line_closed", "special/formations/column_closed"];

/// Names of the units that the Gauls send.
#[derive(Clone, Debug, Serialize, Deserialize)]
struct People {
    ships: Vec<String>,
    engines: Vec<String>,
    civilians: Vec<String>,
    healers: Vec<String>,
    champions: Vec<String>,
    soldiers: Vec<String>,
    heroes: Vec<String>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Gauls {
    people: People,
    centres: Vec<Id>,
    ships: Vec<Id>,
    heroes: Vec<Id>,
    /// Ships on their way to the shore: where they land and the letter of the points that the troops patrol afterwards.
    landings: BTreeMap<Id, (Vec2, String)>,
    next_town_attack: Option<u64>,
    next_ships: u64,
    next_filling: u64,
    next_landing: Option<u64>,
    next_look: u64,
}

fn towns_send(now: f64) -> usize {
    (now * 1.5).round().clamp(0.0, 20.0) as usize
}

impl Gauls {
    pub fn new(world: &mut World) -> Self {
        let any = Wanted { without_barracks: true, ..Wanted::default() };
        let people = People {
            ships: world.names_of("Trireme", "gaul", any),
            engines: world.names_of("Siege", "gaul", any),
            civilians: world.names_of("Civilian", "gaul", any),
            healers: world.names_of("Healer", "gaul", any),
            champions: world.names_of("Champion", "gaul", any),
            soldiers: world.names_of("CitizenSoldier", "gaul", Wanted { rank: Some("Basic"), ..any }),
            heroes: ["viridomarus", "vercingetorix", "brennus"].map(|n| format!("units/gaul/hero_{n}")).to_vec(),
        };
        // The people at the meeting place celebrate.
        let humans = world.of_player(GAIA, "Human");
        for id in &humans {
            if world.random.fraction() < 0.75 {
                world.scripts.rites.insert(*id);
            }
        }
        world.make_defensive(&humans);
        let infantry = world.names_of("Champion+Infantry", "gaul", any);
        let throwers = world.names_of("Infantry+Ranged", "gaul", any);
        world.fill_buildings(GAIA, "House", &[people.civilians.clone(), people.healers.clone()].concat(), 1.0);
        world.fill_buildings(GAIA, "CivCentre", &people.champions, 1.0);
        world.fill_buildings(GAIA, "Temple", &people.champions, 1.0);
        world.fill_buildings(GAIA, "Tower", &infantry, 1.0);
        world.man_walls(GAIA, "Outpost", &throwers, 1.0);
        let centres = world.of_player(GAIA, "CivCentre");
        for &centre in &centres {
            let sheep = vec!["gaia/fauna_sheep".to_owned()];
            for (count, names) in [(8, &people.soldiers), (13, &people.champions), (4, &people.healers), (5, &people.civilians), (10, &sheep)] {
                let Some(name) = world.random.pick(names).cloned() else { continue };
                let guards = world.spawn_around(centre, &name, count);
                world.make_defensive(&guards);
            }
        }
        let first_landing = minutes(world.random.from_to(5.0, 7.0));
        Self { people, next_town_attack: (!centres.is_empty()).then_some(0), centres, ships: Vec::new(), heroes: Vec::new(), landings: BTreeMap::new(), next_ships: 0, next_filling: 0, next_landing: Some(first_landing), next_look: 0 }
    }

    pub fn step(&mut self, world: &mut World) {
        let ours = |world: &World, id: &Id| world.object(*id).is_some_and(|o| o.owner == GAIA);
        for list in [&mut self.centres, &mut self.ships, &mut self.heroes] {
            list.retain(|id| ours(world, id));
        }
        self.landings.retain(|id, _| ours(world, id));
        let time = world.time;
        if self.next_town_attack.is_some_and(|next| time >= next) {
            self.attack_from_towns(world);
            self.next_town_attack = (!self.centres.is_empty()).then(|| time + minutes(world.random.from_to(6.0, 8.0)));
        }
        if time >= self.next_ships {
            self.send_ships(world);
            self.next_ships = time + minutes(world.random.from_to(8.0, 10.0));
            self.next_filling = time;
        }
        if time >= self.next_filling {
            self.fill_ships(world);
            self.next_filling = time + minutes(world.random.from_to(4.0, 5.0));
        }
        if self.next_landing.is_some_and(|next| time >= next) {
            self.next_landing = self.order_landing(world).then(|| time + minutes(world.random.from_to(5.0, 7.0)));
        }
        if time >= self.next_look {
            self.next_look = time + 5_000_000;
            self.land(world);
        }
    }

    fn is_left(world: &World, place: Vec2) -> bool {
        let side = crate::fixed::Fixed::int(world.ground.side());
        let middle = Vec2::new(side / 2, side / 2);
        let Some(river) = world.scripts.places_of("I").first().map(|p| *p - middle) else { return true };
        let way = place - middle;
        i64::from(way.x.0) * i64::from(river.z.0) - i64::from(way.z.0) * i64::from(river.x.0) < 0
    }

    /// On which banks something stands that is worth an attack.
    fn banks(world: &mut World) -> [bool; 2] {
        let mut banks = [false; 2];
        for id in world.of_all_players(ENGINE_PREY) {
            if let Some(place) = world.place_in_world(id) {
                banks[usize::from(!Self::is_left(world, place))] = true;
            }
        }
        banks
    }

    fn troop(&self, world: &mut World, now: f64, with_engines: bool, count: usize) -> Vec<(String, usize)> {
        let champions = ((now - 25.0) / 75.0).clamp(0.0, 1.0);
        let hero = world.random.fraction() < ((now - 25.0) / 60.0).clamp(0.0, 1.0);
        // Every hero exists only once.
        let free: Vec<String> = self.people.heroes.iter().filter(|n| !self.heroes.iter().any(|h| world.object(*h).is_some_and(|o| o.kind.name == **n))).cloned().collect();
        let engines = if with_engines { 1 + ((now / 30.0).floor() as usize).min(2) } else { 0 };
        let healers = world.random.from_to(0.0, 0.1);
        let parts = [Part::fixed(&free, usize::from(hero)), Part::fixed(&self.people.engines, engines), Part::weighted(&self.people.healers, healers), Part::weighted(&self.people.champions, champions), Part::weighted(&self.people.soldiers, 1.0 - champions)];
        compose(&mut world.random, &parts, count)
    }

    fn remember_hero(&mut self, name: &str, new: &[Id]) {
        if self.people.heroes.iter().any(|h| h == name) {
            self.heroes.extend(new.first());
        }
    }

    fn attack_from_towns(&mut self, world: &mut World) {
        let now = world.minutes();
        let banks = Self::banks(world);
        for centre in self.centres.clone() {
            let Some(place) = world.place_in_world(centre) else { continue };
            let left = Self::is_left(world, place);
            if !banks[usize::from(!left)] {
                continue;
            }
            let mut all = Vec::new();
            for (name, count) in self.troop(world, now, false, towns_send(now)) {
                let new = world.spawn_around(centre, &name, count);
                self.remember_hero(&name, &new);
                all.extend(new);
            }
            Self::attack_and_patrol(world, &all, SOLDIER_PREY, if left { "G" } else { "H" }, false);
        }
    }

    fn send_ships(&mut self, world: &mut World) {
        let players = world.active().len() as f64;
        let limit = ((world.minutes() / 10.0).min(1.5) * players).round().max(2.0) as usize;
        // Ships that are still there are subtracted and yet count again below, so there are never as many as the limit says.
        let wanted = limit.saturating_sub(self.ships.len());
        let places = world.scripts.places_of("A");
        while self.ships.len() < wanted {
            let (Some(place), Some(name)) = (world.random.pick(&places).copied(), world.random.pick(&self.people.ships).cloned()) else { break };
            let new = world.spawn_at(place, &name, 1, GAIA);
            if new.is_empty() {
                break;
            }
            self.ships.extend(new);
        }
        for ship in self.ships.clone() {
            Self::attack_and_patrol(world, &[ship], SHIP_PREY, "B", true);
        }
    }

    fn fill_ships(&mut self, world: &mut World) {
        let now = world.minutes();
        let full = (now * 2.0).round().min(30.0) as usize;
        for ship in self.ships.clone() {
            let aboard = world.object(ship).map_or(0, |o| o.garrison.len());
            for (name, count) in self.troop(world, now, true, full.saturating_sub(aboard)) {
                let new = world.spawn_inside(ship, &name, count);
                self.remember_hero(&name, &new);
            }
        }
    }

    /// Healers follow the strongest, everybody else attacks the closest enemy on this bank and then patrols.
    fn attack_and_patrol(world: &mut World, ids: &[Id], prey: &str, letter: &str, attack: bool) {
        let out: Vec<Id> = ids.iter().copied().filter(|id| world.place_in_world(*id).is_some()).collect();
        let healers = world.matching(&out, "Healer");
        if !healers.is_empty() {
            let mut strong = world.matching(&out, "Hero Champion");
            if strong.is_empty() {
                strong = world.matching(&out, "Soldier");
            }
            if let Some(friend) = world.random.pick(&strong).copied() {
                world.send(&healers, Duty::Guard(friend), false);
            }
        }
        let fighters = world.matching(&out, "!Healer");
        let Some(from) = fighters.first().and_then(|id| world.place_in_world(*id)) else { return };
        if attack {
            let left = Self::is_left(world, from);
            let targets = world.of_all_players(prey).into_iter().filter_map(|id| Some((id, world.place_in_world(id)?))).filter(|(_, at)| Self::is_left(world, *at) == left);
            if let Some((_, target)) = targets.map(|(id, at)| ((at - from).square(), id)).min() {
                world.send(&fighters, Duty::Attack { target, capture: false }, true);
            }
        }
        let mut places = world.scripts.places_of(letter);
        world.random.shuffle(&mut places);
        for place in places.into_iter().take(PATROLS) {
            world.send(&fighters, Duty::Patrol(place, hunt(prey)), true);
        }
    }

    /// Send the ships to the banks where enemies live; false if there are none left.
    fn order_landing(&mut self, world: &mut World) -> bool {
        let banks = Self::banks(world);
        if banks == [false; 2] {
            return false;
        }
        let mut ships = self.ships.clone();
        world.random.shuffle(&mut ships);
        let left = match banks {
            [true, true] => (ships.len() as f64 / 2.0).round() as usize,
            [true, false] => ships.len(),
            _ => 0,
        };
        for (at, ship) in ships.into_iter().enumerate() {
            let (shore, land) = if at < left { ("C", "E") } else { ("D", "F") };
            let places = world.scripts.places_of(shore);
            let Some(place) = world.random.pick(&places).copied() else { continue };
            world.send(&[ship], Duty::Walk(place), false);
            self.landings.insert(ship, (place, land.to_owned()));
        }
        true
    }

    fn land(&mut self, world: &mut World) {
        for (ship, (shore, letter)) in self.landings.clone() {
            let near = world.place_in_world(ship).is_some_and(|at| (at - shore).length().floor() < LANDING_DISTANCE);
            if !near {
                continue;
            }
            let aboard = world.object(ship).map(|o| o.garrison.clone()).unwrap_or_default();
            let (humans, engines) = (world.matching(&aboard, "Human"), world.matching(&aboard, "Siege"));
            aboard.iter().for_each(|id| { world.ungarrison(*id, false); });
            Self::attack_and_patrol(world, &[ship], SHIP_PREY, "B", true);
            if world.random.fraction() < 0.2 {
                let formation = *world.random.pick(&FORMATIONS).unwrap();
                world.line_up(&humans, formation);
            }
            Self::attack_and_patrol(world, &engines, ENGINE_PREY, &letter, true);
            Self::attack_and_patrol(world, &humans, SOLDIER_PREY, &letter, true);
            self.landings.remove(&ship);
        }
    }
}
