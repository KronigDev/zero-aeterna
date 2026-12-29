//! Nature against everybody: floods and wolves.
use super::minutes;
use crate::commands::Duty;
use crate::fixed::{Fixed, Vec2};
use crate::ground::Rect;
use crate::obstacles::Id;
use crate::world::{GAIA, World};
use serde::{Deserialize, Serialize};

impl World {
    /// Let the water rise. Whoever lives drowns, everything else stays under water where nobody can use it.
    fn raise_water(&mut self, level: Fixed, deepest: Fixed) {
        self.ground.set_water(level);
        self.obstacles.changed.clear();
        let side = Fixed::int(self.ground.side());
        let all = Rect::new(Vec2::new(side / 2, side / 2), Fixed::ZERO, side, side);
        self.ground.update(&[all], self.obstacles.all());
        for id in self.ids() {
            let Some((object, place)) = self.object(id).zip(self.place_in_world(id)) else { continue };
            // Ships and docks swim, and whoever stands on a wall is high enough.
            if object.kind.look.floats || object.formation.is_some() || object.turret.is_some() || object.kind.name.starts_with("sunken|") {
                continue;
            }
            if self.ground.height(place) + object.kind.look.altitude + deepest >= level {
                continue;
            }
            if object.kind.health.is_some() && self.has_class(id, "Organic") {
                self.die(id, None);
                continue;
            }
            let (name, angle) = (format!("sunken|{}", object.kind.name.trim_start_matches("resource|")), self.body(id).unwrap().angle);
            self.remove(id);
            if let Ok(kind) = self.kinds.get(&name) {
                self.add_as(id, kind, GAIA, place, angle, None);
            }
        }
        self.update_ground();
    }
}

/// The land is flooded twice.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Flood {
    /// When a rise begins and how far it goes.
    plans: Vec<(u64, Fixed)>,
    warnings: Vec<u64>,
    next: u64,
}

const FLOOD_DEPTH: Fixed = Fixed::int(2);

impl Flood {
    pub fn new(world: &mut World, wish: Option<&str>) -> Option<Self> {
        let now = world.ground.water();
        match wish {
            Some("Shallow") => return None,
            Some("Deep") => {
                world.raise_water(now + Fixed::ONE, FLOOD_DEPTH);
                return None;
            }
            _ => {}
        }
        let plans = vec![(260_000_000, now + Fixed::ONE), (1_560_000_000, now + Fixed::int(5))];
        Some(Self { warnings: plans.iter().map(|p| p.0 - 14_400_000).collect(), plans, next: 0 })
    }

    pub fn step(&mut self, world: &mut World) {
        let time = world.time;
        if self.warnings.first().is_some_and(|w| time >= *w) {
            self.warnings.remove(0);
            world.announce("The flood continues. Soon the waters will swallow the land. You should evacuate the units.", 10_000_000, false);
        }
        let Some(&(begins, aim)) = self.plans.first() else { return };
        if time < begins.max(self.next) {
            return;
        }
        self.next = time + 2_400_000;
        let level = (world.ground.water() + Fixed::ONE / 2).min(aim);
        if level >= aim {
            self.plans.remove(0);
        }
        world.raise_water(level, FLOOD_DEPTH);
    }
}

/// It rains without end, until only the mountains are left.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Rain {
    warned: bool,
    next: Option<u64>,
}

const HIGHEST: i32 = 70;
const WARNINGS: [&str; 4] = ["It keeps on raining, we will have to evacuate soon!", "The rivers are standing high, we need to find a safe place!", "We have to find dry ground, our lands will drown soon!", "The lakes start swallowing the land, we have to find shelter!"];

impl Rain {
    pub fn new(world: &mut World, begins: f64) -> Self {
        for tower in world.of_player(GAIA, "Tower") {
            let room = world.object(tower).unwrap().kind.garrison.as_ref().map_or(0, |g| g.max.floor());
            world.spawn_inside(tower, "units/rome/champion_infantry_swordsman_02", room.max(0) as usize);
        }
        Self { warned: false, next: Some(minutes(begins)) }
    }

    pub fn step(&mut self, world: &mut World) {
        let Some(next) = self.next else { return };
        if !self.warned && world.time + minutes(1.0) >= next {
            self.warned = true;
            let text = *world.random.pick(&WARNINGS).unwrap();
            world.announce(text, minutes(1.0), false);
        }
        if world.time < next {
            return;
        }
        let level = world.ground.water() + Fixed::ONE;
        world.raise_water(level, Fixed::ONE);
        self.next = (level < Fixed::int(HIGHEST)).then(|| world.time + minutes(world.random.from_to(0.5, 1.0)));
    }
}

/// Hungry wolves come over the ice.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Wolves {
    next: u64,
}

impl Wolves {
    pub fn new(world: &mut World) -> Self {
        for player in world.players.iter_mut().skip(1) {
            player.disabled_technologies.extend(["gather_lumbering_ironaxes", "gather_lumbering_sharpaxes", "gather_lumbering_strongeraxes", "gather_wicker_baskets"].map(str::to_owned));
        }
        Self { next: minutes(5.0) }
    }

    pub fn step(&mut self, world: &mut World) {
        if world.time < self.next {
            return;
        }
        let count = (world.random.from_to(1.0, 3.0)).round() as usize;
        let prey: Vec<(Id, Vec2)> = world.of_all_players("Organic+!Domestic").into_iter().filter_map(|id| Some((id, world.place_in_world(id)?))).collect();
        for place in world.scripts.places_of("A") {
            let pack = world.spawn_at(place, "gaia/fauna_wolf_arctic_violent", count, GAIA);
            let Some(from) = pack.first().and_then(|w| world.place_in_world(*w)) else { continue };
            let mut nearest: Vec<(i64, Id)> = prey.iter().map(|(id, at)| ((*at - from).square(), *id)).collect();
            nearest.sort_unstable();
            for (_, target) in nearest.into_iter().take(3) {
                world.send(&pack, Duty::Attack { target, capture: false }, true);
            }
        }
        self.next = world.time + minutes(world.random.from_to(2.0, 4.0));
    }
}

