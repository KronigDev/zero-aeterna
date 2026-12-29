//! Survival of the fittest: waves of champions and engines from all peoples, and a civilian who fetches treasures.
use super::troops::{Part, Wanted, compose};
use super::{ALL, minutes};
use crate::commands::{Duty, Hunt};
use crate::obstacles::Id;
use crate::world::{Event, GAIA, World};
use serde::{Deserialize, Serialize};

const LONGEST_PAUSE: f64 = 4.0;
const FIRST_ATTACKERS: f64 = 5.0;
/// Growth of the waves in a minute.
const GROWTH: f64 = 1.05;
const MOST_ATTACKERS: f64 = 200.0;
const TREASURES: [&str; 9] = ["gaia/treasure/food_barrel", "gaia/treasure/food_bin", "gaia/treasure/food_crate", "gaia/treasure/food_jars", "gaia/treasure/metal", "gaia/treasure/stone", "gaia/treasure/wood", "gaia/treasure/wood", "gaia/treasure/wood"];

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
struct Army {
    heroes: Vec<String>,
    champions: Vec<String>,
    engines: Vec<String>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Survival {
    armies: Vec<Army>,
    centres: Vec<Option<Id>>,
    civilians: Vec<Option<Id>>,
    /// The last hero that came against each player.
    heroes: Vec<Option<Id>>,
    next_wave: Option<u64>,
    next_treasure: u64,
}

/// A power with any exponent, exactly the same on every machine.
fn growth(base: f64, exponent: f64) -> f64 {
    let whole = exponent.max(0.0).floor();
    (0..whole as u32).fold(1.0, |power, _| power * base) * (1.0 + (base - 1.0) * (exponent - whole))
}

impl Survival {
    pub fn new(world: &mut World) -> Self {
        let mut civs = world.kinds.folders("units");
        civs.retain(|c| world.kinds.exists(&format!("special/players/{c}")));
        // Mercenaries and others who belong to nobody come as well.
        civs.push("gaia".to_owned());
        // Only those who cannot be promoted.
        let champions = Wanted { rank: Some(""), ..Wanted::default() };
        let armies = civs.iter().map(|civ| Army {
            heroes: world.names_of("Hero", civ, champions),
            champions: world.names_of("Champion+!Elephant", civ, champions),
            engines: world.names_of("Siege Champion+Elephant", civ, Wanted { pack: Some("packed"), ..Wanted::default() }),
        }).filter(|a| !a.champions.is_empty()).collect();
        let count = world.players.len();
        let mut survival = Self { armies, centres: vec![None; count], civilians: vec![None; count], heroes: vec![None; count], next_wave: None, next_treasure: 0 };
        for player in 1..count {
            survival.centres[player] = world.of_player(player as u8, "CivilCentre").first().copied();
            survival.civilians[player] = world.of_player(player as u8, "Civilian").first().copied();
            if let Some(civilian) = survival.civilians[player] {
                world.object_mut(civilian).unwrap().invulnerable = true;
            }
            let civ = world.players[player].civ.clone();
            let own = ["corral", "farmstead", "field", "storehouse", "rotarymill", "civil_centre", "military_colony", "wallset_stone", "dock"].map(|n| format!("structures/{civ}/{n}"));
            let others = ["units/maur/support_elephant", "structures/rome/wallset_siege", "structures/wallset_palisade", "structures/brit/crannog", "structures/cart/super_dock", "structures/ptol/lighthouse"].map(str::to_owned);
            world.players[player].disabled_kinds.extend(own.into_iter().chain(others));
        }
        survival.place_treasures(world);
        let first = minutes(world.random.from_to(4.0, 6.0));
        world.announce("The first wave will start in %(time)s!", first, false);
        survival.next_wave = Some(world.time + first);
        survival
    }

    fn place_treasures(&mut self, world: &mut World) {
        let letter = *world.random.pick(&["B", "C", "D"]).unwrap();
        for place in world.scripts.places_of(letter) {
            let name = *world.random.pick(&TREASURES).unwrap();
            // Treasures do not walk, so they lie exactly here.
            let _ = world.add(name, GAIA, place, crate::fixed::Fixed::ZERO);
        }
        self.next_treasure = world.time + minutes(world.random.from_to(3.0, 5.0));
    }

    pub fn step(&mut self, world: &mut World) {
        for player in 1..self.centres.len() {
            let lost = |id: Option<Id>| id.is_some_and(|id| world.object(id).is_none_or(|o| usize::from(o.owner) != player));
            let (centre, civilian) = (lost(self.centres[player]), lost(self.civilians[player]));
            if civilian {
                let id = self.civilians[player].take().unwrap();
                world.remove(id);
            }
            if centre {
                self.centres[player] = None;
                world.defeat(player as u8, "lost civic center");
            }
        }
        if world.time >= self.next_treasure {
            self.place_treasures(world);
        }
        if self.next_wave.is_some_and(|next| world.time >= next) {
            self.next_wave = self.attack(world).map(|pause| world.time + minutes(pause));
        }
    }

    /// Returns the minutes until the next wave, or nothing if nobody is left.
    fn attack(&mut self, world: &mut World) -> Option<f64> {
        let now = world.minutes();
        let pause = world.random.from_to(0.5, 1.0) * LONGEST_PAUSE;
        let army = world.random.pick(&self.armies)?.clone();
        let count = (FIRST_ATTACKERS * growth(GROWTH, now) * pause / LONGEST_PAUSE).min(MOST_ATTACKERS).ceil() as usize;
        let engines = world.random.from_to(0.2, 0.5);
        let with_hero = now > world.random.from_to(20.0, 60.0);
        let troop = compose(&mut world.random, &[Part::fixed(&army.heroes, usize::from(with_hero)), Part::weighted(&army.engines, engines), Part::weighted(&army.champions, 1.0 - engines)], count);
        let mut came = false;
        for (owner, place) in world.scripts.points_of("A") {
            let player = usize::from(owner);
            let Some(aim) = self.centres.get(player).copied().flatten().and_then(|c| world.place_in_world(c)) else { continue };
            for (name, count) in &troop {
                let is_hero = army.heroes.contains(name);
                if is_hero && self.heroes[player].is_some_and(|h| world.object(h).is_some()) {
                    continue;
                }
                let group = world.spawn_at(place, name, *count, GAIA);
                world.send(&group, Duty::AttackWalk(aim, Hunt::default()), true);
                if is_hero {
                    self.heroes[player] = group.first().copied();
                }
            }
            came = true;
        }
        if !came {
            return None;
        }
        world.events.push(Event::Told(ALL, "An enemy wave is attacking!", 0));
        Some(pause)
    }
}
