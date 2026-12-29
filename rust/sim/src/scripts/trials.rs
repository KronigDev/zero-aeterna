//! Demonstrations and trials of the original: crowds that walk through each other, archers against dancers, chases, ships that
//! pick people up, and a field with everything that exists.
use super::ALL;
use crate::commands::Duty;
use crate::fixed::{Fixed, Vec2};
use crate::arms::Stance;
use crate::kind::Shape;
use crate::obstacles::Id;
use crate::world::{Event, GAIA, World};
use data::modifications::Change;
use serde::{Deserialize, Serialize};

const SPEARMAN: &str = "units/athen/infantry_spearman_b";
const RIDER: &str = "units/athen/cavalry_swordsman_b";
const THROWING_RIDER: &str = "units/athen/cavalry_javelineer_b";
const ARCHER: &str = "units/maur/infantry_archer_b";
const THROWER: &str = "units/mace/infantry_javelineer_b";
const MARINE: &str = "units/athen/infantry_marine_archer_b";
const FAST_RIDER: &str = "units/athen/cavalry_swordsman_a";
const RAM: &str = "units/brit/siege_ram";
const ELEPHANT: &str = "units/cart/champion_elephant";
const SHIP: &str = "units/athen/ship_arrow";
const STOREHOUSE: &str = "structures/athen/storehouse";
const HOUSE: &str = "structures/athen/house";
const TREE: &str = "gaia/tree/acacia";
const TRADER: &str = "units/mace/support_trader";
const CIVILIAN: &str = "units/mace/support_civilian";
const BOX: &str = "special/formations/box";
const LONG: &str = "structures/palisades_long";
const MEDIUM: &str = "structures/palisades_medium";
const SHORT: &str = "structures/palisades_short";

const SECOND: u64 = 1_000_000;
const QUARTER: f64 = std::f64::consts::FRAC_PI_2;

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub enum Trial {
    Dancing,
    Chasing,
    Pushing,
    Motion,
    Pickup,
    Everything,
    Triggers,
    Flight,
}

/// People whose fate decides a trial.
#[derive(Clone, Debug, Serialize, Deserialize)]
struct Round {
    number: usize,
    begun: u64,
    /// Who is hunted, and who hunts.
    prey: Vec<Id>,
    hunters: Vec<Id>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Trials {
    trial: Trial,
    /// How many of the steps have been taken.
    step: usize,
    rounds: Vec<Round>,
    /// Number of the round, whether the prey was caught and after how many microseconds.
    pub results: Vec<(usize, bool, u64)>,
    /// A ship that calls for somebody else as soon as the first one is on board.
    ship: Option<Id>,
    /// Vanishes after a while.
    bar: Option<(Id, u64)>,
}

/// Shortcuts for setting up trials.
impl World {
    fn put(&mut self, x: f64, z: f64, name: &str, owner: u8) -> Id {
        self.put_turned(x, z, name, owner, 0.0)
    }

    fn put_turned(&mut self, x: f64, z: f64, name: &str, owner: u8, angle: f64) -> Id {
        self.add(name, owner, spot(x, z), Fixed::from_f64(angle)).unwrap_or(0)
    }

    fn tell(&mut self, owner: u8, ids: &[Id], duty: Duty, queued: bool) {
        self.command_units(owner, ids, &duty, queued, false, None);
    }

    fn walk_to(&mut self, owner: u8, id: Id, x: f64, z: f64, queued: bool) {
        self.tell(owner, &[id], Duty::Walk(spot(x, z)), queued);
    }

    fn walk_together(&mut self, ids: &[Id], x: f64, z: f64, queued: bool) {
        self.command_units(1, ids, &Duty::Walk(spot(x, z)), queued, false, Some(BOX));
    }

    /// A unit of the first player that sets off at once.
    fn walker(&mut self, name: &str, from: (f64, f64), to: (f64, f64)) -> Id {
        let id = self.put(from.0, from.1, name, 1);
        self.walk_to(1, id, to.0, to.1, false);
        id
    }

    fn house_rule(&mut self, player: u8, value: &str, affects: &str, change: &str) {
        if let Some(owner) = self.players.get_mut(usize::from(player)) {
            owner.house_rules.push((value.to_owned(), affects.to_owned(), Change::Replace(change.to_owned())));
            self.renew_player(player);
        }
    }

    fn forbid_promotions(&mut self) {
        for player in [1, 2] {
            self.house_rule(player, "Promotion/RequiredXp", "Unit", "50000");
        }
    }
}

fn spot(x: f64, z: f64) -> Vec2 {
    Vec2::new(Fixed::from_f64(x), Fixed::from_f64(z))
}

/// Numbers from `from` to `to` in steps.
fn steps(from: i32, to: i32, step: usize) -> impl Iterator<Item = f64> + Clone {
    (from..=to).step_by(step).map(f64::from)
}

fn grid(from: i32, to: i32, step: usize) -> impl Iterator<Item = (f64, f64)> {
    steps(from, to, step).flat_map(move |x| steps(from, to, step).map(move |z| (x, z)))
}

impl Trials {
    pub fn new(trial: Trial, world: &mut World) -> Self {
        match trial {
            Trial::Dancing => {
                world.house_rule(1, "Vision/Range", "Unit", "5");
                world.forbid_promotions();
            }
            Trial::Chasing => world.forbid_promotions(),
            Trial::Everything => show_everything(world),
            _ => {}
        }
        Self { trial, step: 0, rounds: Vec::new(), results: Vec::new(), ship: None, bar: None }
    }

    pub fn step(&mut self, world: &mut World, events: &[Event]) {
        // What happens when, in milliseconds.
        let plan: &[u64] = match self.trial {
            Trial::Dancing => &[3000, 150_000, 151_000, 300_000],
            Trial::Chasing | Trial::Motion => &[3000],
            Trial::Pushing => &[4000, 300_000],
            Trial::Pickup => &[200],
            Trial::Everything => &[],
            Trial::Triggers => &[10_000, 15_000, 20_000],
            Trial::Flight => &[1000, 6000],
        };
        while plan.get(self.step).is_some_and(|at| world.time >= at * 1000) {
            self.step += 1;
            match (self.trial, self.step) {
                (Trial::Dancing, 1 | 3) => self.let_dance(world),
                (Trial::Dancing, 2) => world.house_rule(2, "Attack/Ranged/Projectile/Spread", "Unit", "0"),
                (Trial::Dancing, 4) => world.let_win(2, "trigger"),
                (Trial::Chasing, _) => self.let_chase(world),
                (Trial::Pushing, 1) => push(world),
                (Trial::Pushing, _) => world.let_win(1, "trigger"),
                (Trial::Motion, _) => self.bar = Some((set_in_motion(world), world.time + 4 * SECOND)),
                (Trial::Pickup, _) => self.ship = pick_up(world),
                (Trial::Triggers, _) => world.events.push(Event::Told(ALL, "Testing the yes-no dialog. Do you want to say sure or rather not?", -1)),
                (Trial::Flight, 1) => world.events.push(Event::Told(ALL, "Cutscene starts after 5 seconds", 0)),
                (Trial::Flight, _) => world.begin_flight("test"),
                _ => {}
            }
        }
        if let Some((bar, _)) = self.bar.take_if(|(_, until)| world.time >= *until) {
            world.remove(bar);
        }
        if let Some(ship) = self.ship
            && world.object(ship).is_none_or(|s| !s.garrison.is_empty())
        {
            self.ship = None;
            if world.object(ship).is_some() && let Some((_, place)) = world.scripts.points_of("C").first().copied() {
                board(world, ship, place, 1, 0.0);
            }
        }
        match self.trial {
            Trial::Dancing | Trial::Chasing => self.judge(world),
            Trial::Triggers => report(world, events),
            _ => {}
        }
    }

    /// End the rounds that are decided.
    fn judge(&mut self, world: &mut World) {
        let chase = self.trial == Trial::Chasing;
        for round in std::mem::take(&mut self.rounds) {
            let gone = |id: &Id| world.object(*id).is_none();
            let caught = gone(&round.prey[0]);
            let idle = world.object(round.prey[0]).is_some_and(|o| o.orders.list.is_empty() && o.formation.is_none());
            let over = if chase { round.prey.iter().chain(&round.hunters).any(gone) } else { caught || idle && world.time > round.begun + SECOND };
            if !over {
                self.rounds.push(round);
                continue;
            }
            self.results.push((round.number, caught, world.time - round.begun));
            for id in round.prey.iter().chain(&round.hunters) {
                if world.object(*id).is_some() {
                    world.remove(*id);
                }
            }
        }
    }

    fn let_dance(&mut self, world: &mut World) {
        #[derive(Clone, Copy)]
        enum Dance {
            Line,
            Square,
            Zigzag,
            Patrol,
            Formation,
        }
        use Dance::{Formation, Line, Patrol, Square, Zigzag};
        // Hunter, dancer, width of the dance, distance and number of the hunters.
        let rounds = [
            (Line, ARCHER, SPEARMAN, 5, 50, 1),
            (Line, ARCHER, SPEARMAN, 20, 50, 1),
            (Line, ARCHER, SPEARMAN, 5, 50, 4),
            (Line, ARCHER, RIDER, 5, 50, 1),
            (Line, ARCHER, RIDER, 20, 50, 1),
            (Line, THROWER, SPEARMAN, 5, 20, 1),
            (Line, THROWER, SPEARMAN, 20, 20, 1),
            (Line, THROWER, SPEARMAN, 5, 20, 4),
            (Line, THROWER, RIDER, 5, 20, 1),
            (Line, THROWER, RIDER, 20, 20, 1),
            (Patrol, ARCHER, RIDER, 5, 50, 1),
            (Patrol, THROWER, RIDER, 5, 20, 1),
            (Square, ARCHER, SPEARMAN, 5, 50, 1),
            (Square, ARCHER, SPEARMAN, 5, 50, 5),
            (Square, ARCHER, RIDER, 5, 50, 1),
            (Square, ARCHER, RIDER, 5, 50, 5),
            (Zigzag, ARCHER, SPEARMAN, 3, 50, 1),
            (Zigzag, ARCHER, SPEARMAN, 3, 50, 5),
            (Zigzag, THROWER, SPEARMAN, 3, 20, 5),
            (Zigzag, ARCHER, RIDER, 3, 50, 1),
            (Zigzag, ARCHER, RIDER, 3, 50, 5),
            (Formation, ARCHER, SPEARMAN, 25, 50, 5),
            (Formation, ARCHER, RIDER, 25, 50, 5),
            (Formation, ARCHER, SPEARMAN, 50, 50, 5),
            (Formation, ARCHER, RIDER, 50, 50, 5),
        ];
        let (mut x, mut z) = (100.0, 100.0);
        for (number, (dance, hunter, dancer, width, distance, count)) in rounds.into_iter().enumerate() {
            let (width, distance) = (f64::from(width), f64::from(distance));
            let mut prey = Vec::new();
            if let Formation = dance {
                prey.extend((0..16).map(|i| world.put(x + f64::from(i / 4), z + f64::from(i % 4), dancer, 1)));
                for i in 0..100 {
                    world.walk_together(&prey, x, z + width * f64::from(i % 2), i != 0);
                }
            } else {
                let id = world.put(x, z, dancer, 1);
                prey.push(id);
                match dance {
                    Line => (0..100).for_each(|i| world.walk_to(1, id, x, z + width * f64::from(i % 2), true)),
                    Square => {
                        let half = width / 2.0;
                        for (dx, dz) in [(half, half), (half, -half), (-half, -half), (-half, half)].repeat(25) {
                            world.walk_to(1, id, x + dx, z + dz, true);
                        }
                    }
                    Zigzag => {
                        for i in [1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 2].repeat(12) {
                            world.walk_to(1, id, x + width * f64::from(i), z + if i % 2 == 1 { width } else { -width }, true);
                        }
                    }
                    _ => world.tell(1, &[id], Duty::Patrol(spot(x, z + width), Default::default()), true),
                }
            }
            let mut hunters = Vec::new();
            for i in (0..count).map(f64::from) {
                let id = world.put(x + distance + i, z, hunter, 2);
                world.walk_to(2, id, x + distance, z + i * 2.0, true);
                world.tell(2, &[id], Duty::Attack { target: prey[0], capture: false }, true);
                hunters.push(id);
            }
            self.rounds.push(Round { number, begun: world.time, prey, hunters });
            x += 70.0;
            if x >= 520.0 {
                (x, z) = (100.0, z + 70.0);
            }
        }
        // Not really a dance, but it can still fail.
        let dancer = world.put(200.0, 300.0, THROWING_RIDER, 1);
        for (x, z) in [(300.0, 400.0), (400.0, 300.0), (300.0, 200.0), (200.0, 300.0)].repeat(5) {
            world.walk_to(1, dancer, x, z, true);
        }
        let hunter = world.put(200.0, 290.0, RIDER, 2);
        world.tell(2, &[hunter], Duty::Attack { target: dancer, capture: false }, true);
        self.rounds.push(Round { number: rounds.len(), begun: world.time, prey: vec![dancer], hunters: vec![hunter] });
    }

    fn let_chase(&mut self, world: &mut World) {
        // Hunter, prey and whether the prey walks away by order. Everything twice: once the hunter appears first, once the prey.
        let hunts = [
            (RIDER, THROWING_RIDER, true),
            (RIDER, ARCHER, true),
            (SPEARMAN, "units/mace/infantry_pikeman_b", true),
            (RIDER, TRADER, true),
            (THROWER, TRADER, false),
            (SPEARMAN, TRADER, false),
            (RIDER, "gaia/fauna_muskox", true),
            (RIDER, CIVILIAN, false),
            (SPEARMAN, CIVILIAN, false),
            (SPEARMAN, "units/mace/siege_ram", true),
            (ARCHER, SPEARMAN, true),
            (THROWER, SPEARMAN, true),
            (THROWING_RIDER, SPEARMAN, true),
            (THROWING_RIDER, ARCHER, true),
            (THROWING_RIDER, CIVILIAN, false),
        ];
        let mut x = 130.0;
        for (number, (hunter, prey, walks)) in hunts.into_iter().flat_map(|h| [h, h]).enumerate() {
            // The rams are not hunted; somebody wants to get in.
            let entering = prey == "units/mace/siege_ram";
            let (z, ahead, side) = if entering { (150.0, 50.0, 1) } else { (80.0, 40.0, 2) };
            let (hunter, prey) = if number % 2 == 1 {
                let first = world.put(x, z, hunter, side);
                (first, world.put(x, z + ahead, prey, 1))
            } else {
                let first = world.put(x, z + ahead, prey, 1);
                (world.put(x, z, hunter, side), first)
            };
            if walks {
                world.walk_to(1, prey, x, 900.0, true);
            }
            world.tell(side, &[hunter], if entering { Duty::Garrison(prey) } else { Duty::Attack { target: prey, capture: false } }, true);
            self.rounds.push(Round { number, begun: world.time, prey: vec![prey], hunters: vec![hunter] });
            x += 15.0;
        }
    }
}

/// Crowds that have to push their way through others.
fn push(world: &mut World) {
    let forest = |world: &mut World, x: f64, z: f64, reach: i32, step: usize, who: &str, walker: &str| {
        for (dx, dz) in grid(-reach, reach, step) {
            world.put(x + dx, z + 50.0 + dz, who, 1);
        }
        world.walker(walker, (x, z), (x, z + 100.0));
        world.walker(RAM, (x, z - 10.0), (x, z + 100.0));
    };
    // Two crowds change places; the second one stands and aims this far beside the first.
    let cross = |world: &mut World, x: f64, z: f64, aside: f64| {
        for (dx, dz) in grid(0, 18, 2) {
            world.walker(SPEARMAN, (x + dx, z + dz), (x + 10.0, z + 70.0));
        }
        for (dx, dz) in grid(0, 18, 2) {
            world.walker(SPEARMAN, (x + dx + aside, z + dz + 70.0), (x + 10.0 + aside, z));
        }
    };
    let (mut x, mut z) = (100.0, 100.0);
    for number in 0..17 {
        match number {
            0 => forest(world, x, z, 16, 8, SPEARMAN, SPEARMAN),
            1 => forest(world, x, z, 16, 4, SPEARMAN, SPEARMAN),
            2 => forest(world, x, z, 6, 2, SPEARMAN, SPEARMAN),
            3 => forest(world, x, z, 12, 2, RIDER, RIDER),
            4 => {
                if let Ok(site) = world.found(STOREHOUSE, 1, spot(x + 20.0, z + 20.0), Fixed::ZERO) {
                    for i in 0..8 {
                        let id = world.put(x + f64::from(i), z, SPEARMAN, 1);
                        world.tell(1, &[id], Duty::Repair { target: site, go_on: false }, false);
                    }
                }
            }
            5 => {
                world.house_rule(1, "ResourceGatherer/BaseSpeed", "Unit", "100");
                world.house_rule(1, "TerritoryInfluence/Root", "Storehouse", "true");
                let tree = world.put(x + 10.0, z + 10.0, TREE, GAIA);
                if let Some(stock) = world.object_mut(tree).and_then(|o| o.stock.as_mut()) {
                    stock.amount = Some(Fixed::int(30_000));
                }
                world.put(x - 10.0, z - 10.0, STOREHOUSE, 1);
                for i in 0..8 {
                    let id = world.put(x + f64::from(i), z, SPEARMAN, 1);
                    world.tell(1, &[id], Duty::Gather(tree), false);
                }
            }
            6 => cross(world, x, z, 0.0),
            7 => cross(world, x, z, 5.0),
            8 => cross(world, x, z, -5.0),
            9 => {
                for (dx, dz) in grid(0, 16, 4) {
                    world.walker(SPEARMAN, (x + dx, z + dz), (x + 10.0, z + 70.0));
                }
                for (dx, dz) in grid(0, 16, 4) {
                    world.walker(SPEARMAN, (x + dx + 35.0, z + dz + 35.0), (x - 35.0, z + 35.0));
                }
            }
            10 => {
                let herd: Vec<Id> = grid(0, 16, 4).map(|(dx, dz)| (x + dx, z + dz)).collect::<Vec<_>>().into_iter().map(|(x, z)| world.put(x, z, ELEPHANT, 1)).collect();
                world.walk_together(&herd, x, z + 10.0, false);
            }
            12 => {
                for (dx, dz) in (0..4).flat_map(|i| (0..8).map(move |j| (f64::from(i), f64::from(j)))) {
                    world.put(x + dx, z + dz, SPEARMAN, 1);
                    world.put(x + dx, z + 50.0 + dz, SPEARMAN, 2);
                }
            }
            14 => {
                for aside in [0.0, 15.0] {
                    (0..20).for_each(|_| _ = world.put(x + aside, z + aside, SPEARMAN, 1));
                }
            }
            15 => {
                for (dx, dz) in steps(-18, 18, 2).flat_map(|dx| steps(0, 39, 3).map(move |dz| (dx, dz))) {
                    world.walker(SPEARMAN, (x + dx, z + 10.0 + dz), (x, z - 50.0));
                }
                world.walker(RAM, (x - 5.0, z), (x - 5.0, z + 100.0));
                world.walker(ELEPHANT, (x + 5.0, z), (x + 5.0, z + 100.0));
            }
            // Room between the crowds.
            _ => {}
        }
        x += 90.0;
        if x > 1260.0 {
            (x, z) = (100.0, z + 150.0);
        }
    }
}

/// Hard ways for units: through forests, tight exits, crowds and gaps. Returns a palisade that vanishes later.
fn set_in_motion(world: &mut World) -> Id {
    let (mut x, mut z) = (100.0, 100.0);
    let mut bar = 0;
    let crowd = |world: &mut World, x: f64, z: f64, reach: i32, step: usize| {
        for (dx, dz) in grid(-reach, reach, step) {
            let id = world.put(x + dx, z + 50.0 + dz, MARINE, 1);
            world.set_stance_of(id, Stance::Standground);
        }
        world.walker(MARINE, (x, z), (x, z + 100.0));
        world.walker(RAM, (x, z - 10.0), (x, z + 100.0));
    };
    for number in 0..22 {
        let up = (x, z + 100.0);
        match number {
            0 => _ = world.walker(MARINE, (x, z), up),
            1 => {
                world.walker(MARINE, (x, z), up);
                let ahead = world.walker(MARINE, (x, z + 2.0), (x, z + 102.0));
                let guard = world.put(x, z - 2.0, MARINE, 1);
                world.tell(1, &[guard], Duty::Guard(ahead), false);
            }
            2 => {
                world.walker(FAST_RIDER, (x, z), up);
                world.walker(MARINE, (x, z + 4.0), (x, z + 104.0));
            }
            3 => grid(-3, 3, 1).for_each(|(dx, dz)| _ = world.walker(MARINE, (x + dx * 2.0, z + dz * 2.0), up)),
            4 => {
                world.put(x, z + 40.0, HOUSE, 1);
                world.walker(MARINE, (x, z), up);
            }
            5 => {
                world.walker(MARINE, (x, z), up);
                for (dx, dz) in [(-10.0, 40.0), (10.0, 40.0), (-8.0, 70.0), (8.0, 70.0)] {
                    world.put(x + dx, z + dz, HOUSE, 1);
                }
                world.walker(MARINE, (x, z - 10.0), up);
            }
            6 => {
                for back in [0.0, -20.0] {
                    for (dx, dz) in [(0.0, 0.0), (-2.0, 0.0), (2.0, 2.0), (-2.0, 0.0), (2.0, 2.0)] {
                        world.walker(MARINE, (x + dx, z + dz + back), up);
                    }
                    if back == 0.0 {
                        grid(-16, 16, 4).for_each(|(dx, dz)| _ = world.put(x + dx, z + 50.0 + dz, TREE, GAIA));
                    }
                }
            }
            7 => {
                x += 10.0;
                for back in [0.0, -20.0] {
                    grid(-4, 4, 2).for_each(|(dx, dz)| _ = world.walker(MARINE, (x + dx, z + dz + back), (x, z + 100.0)));
                    if back == 0.0 {
                        grid(-16, 16, 8).for_each(|(dx, dz)| _ = world.put(x + dx, z + 50.0 + dz, TREE, GAIA));
                    }
                }
            }
            8 => {
                grid(-4, 4, 2).for_each(|(dx, dz)| _ = world.walker(MARINE, (x + dx, z + dz), up));
                grid(-4, 4, 2).for_each(|(dx, dz)| _ = world.walker(MARINE, (x + dx, z + 100.0 + dz), (x, z)));
            }
            9 => {
                for (dx, dz, turned) in [(0.0, -8.0, false), (0.0, 8.0, false), (-8.0, 0.0, true), (8.0, 0.0, true)] {
                    world.put_turned(x + dx, z + dz, LONG, 1, if turned { QUARTER } else { 0.0 });
                }
                for (dx, dz) in [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)] {
                    world.walker(MARINE, (x + dx, z + dz), (x - dx * 100.0, z - dz * 100.0));
                }
                world.put(x, z + 20.0, LONG, 1);
                bar = world.put(x, z + 36.0, LONG, 1);
                world.put_turned(x - 8.0, z + 28.0, LONG, 1, QUARTER);
                world.put_turned(x + 8.0, z + 28.0, LONG, 1, QUARTER);
                world.walker(MARINE, (x, z + 28.0), up);
            }
            10 => {
                steps(-20, 20, 4).for_each(|dx| _ = world.walker(RAM, (x + dx, z), (x + dx, z + 50.0)));
                world.walker(MARINE, (x, z - 10.0), up);
            }
            11 => crowd(world, x, z, 16, 8),
            12 => crowd(world, x, z, 16, 4),
            13 => crowd(world, x, z, 6, 2),
            14 => {
                for (dx, dz, name, angle) in [
                    (8.0, 0.0, LONG, QUARTER),
                    (8.0, 12.0, LONG, QUARTER),
                    (0.0, 16.0, LONG, 0.0),
                    (0.0, 4.0, MEDIUM, QUARTER),
                    (-8.0, 12.0, LONG, QUARTER),
                    (-16.0, 8.0, LONG, QUARTER),
                    (-4.0, 0.0, MEDIUM, 0.0),
                    (-12.0, 0.0, MEDIUM, 0.0),
                    (-10.0, 8.0, SHORT, QUARTER / 2.0),
                    (0.0, -10.0, LONG, 0.0),
                    (8.0, -5.0, LONG, QUARTER),
                    (-8.0, -7.0, LONG, QUARTER),
                ] {
                    world.put_turned(x + dx, z + dz, name, 1, angle);
                }
                let tree = world.put(x, z + 80.0, TREE, GAIA);
                for dx in steps(-3, 3, 1) {
                    steps(-2, 3, 1).for_each(|dz| _ = world.walker(MARINE, (x + dx, z + dz - 5.0), up));
                    let id = world.put(x + dx, z - 8.0, MARINE, 1);
                    world.tell(1, &[id], Duty::Gather(tree), false);
                }
            }
            15 => {
                let tree = world.put(x, z + 50.0, TREE, GAIA);
                for (dx, dz) in grid(-3, 3, 1).filter(|(dx, dz)| dx.abs() == 3.0 || dz.abs() == 3.0) {
                    world.put(x + dx, z + dz + 50.0, MARINE, 1);
                }
                let id = world.put(x, z, MARINE, 1);
                world.tell(1, &[id], Duty::Gather(tree), false);
            }
            16 | 17 => {
                let places: Vec<_> = grid(-3, 3, 1).collect();
                let troop: Vec<Id> = places.into_iter().map(|(dx, dz)| world.put(x + dx * 2.0, z + dz * 2.0, MARINE, 1)).collect();
                world.addressees(&troop, 1, false, Some(BOX), true);
                let enemy = world.of_player(2, "CivilCentre").first().copied();
                match enemy.filter(|_| number == 17) {
                    Some(target) => world.command_units(1, &troop, &Duty::Attack { target, capture: false }, false, false, Some(BOX)),
                    None => world.walk_together(&troop, x, z + 100.0, false),
                }
            }
            18 => {
                world.put(x, z + 80.0, "structures/athen/civil_centre", 1);
                let hens = [0.0, 3.0, -3.0].map(|dx| world.put(x + dx, z + 50.0, "gaia/fauna_chicken", GAIA));
                let id = world.put(x, z, MARINE, 1);
                world.tell(1, &[id], Duty::Gather(hens[0]), false);
            }
            19 => {
                let houses = [(10, 7), (-10, 7), (0, 0), (8, 20), (-8, 20), (8, 30), (-8, 30), (8, 40), (-8, 40), (10, 93), (-10, 93), (0, 100), (8, 80), (-8, 80)];
                houses.iter().for_each(|(dx, dz)| _ = world.put(x + f64::from(*dx), z + f64::from(*dz), HOUSE, 1));
                world.walker(MARINE, (x, z + 10.0), (x, z + 90.0));
            }
            20 => {
                x += 50.0;
                for (dx, dz) in [(10.0, 60.0), (20.0, 50.0), (30.0, 40.0)] {
                    world.put(x + dx, z + dz, HOUSE, 1);
                    world.put(x - dx, z + dz, HOUSE, 1);
                }
                steps(-4, 4, 1).for_each(|dx| _ = world.put(x + dx, z + 65.0, MARINE, 1));
                world.walker(MARINE, (x, z + 10.0), (x, z + 90.0));
            }
            _ => grid(-5, 5, 1).for_each(|(dx, dz)| _ = world.walker(MARINE, (350.0 + dx, 615.0 + dz), (350.0, 500.0))),
        }
        x += 40.0;
        if x >= 540.0 {
            (x, z) = (100.0, z + 140.0);
        }
    }
    bar
}

fn board(world: &mut World, holder: Id, from: Vec2, count: usize, apart: f64) {
    for i in 0..count {
        let id = world.add(MARINE, 1, from + spot(apart * i as f64, 0.0), Fixed::ZERO).unwrap_or(0);
        world.tell(1, &[id], Duty::Garrison(holder), false);
    }
}

/// People get into rams and ships from everywhere. Returns the ship that calls for a second one later.
fn pick_up(world: &mut World) -> Option<Id> {
    let points = world.scripts.places_of("A");
    let coast = world.scripts.places_of("B");
    let &[plaza_nw, plaza_ne, plaza_se, plaza_sw, road_1, road_2, road_3, road_4, road_5, island_1, island_2, sea_1, sea_2] = points.as_slice() else { return None };
    let new = |world: &mut World, name: &str, place: Vec2| world.add(name, 1, place, Fixed::ZERO).unwrap_or(0);
    let ram = new(world, RAM, plaza_nw);
    board(world, ram, plaza_ne, 5, 1.0);
    let ram = new(world, RAM, road_5);
    board(world, ram, road_1, 5, 1.0);
    let ram = new(world, RAM, plaza_sw);
    for i in 0..6 {
        board(world, ram, [plaza_se, road_1][i % 2] + spot(i as f64, 0.0), 1, 0.0);
    }
    let ram = new(world, RAM, island_1);
    board(world, ram, plaza_se, 3, 1.0);
    let ship = new(world, SHIP, sea_1);
    board(world, ship, plaza_se, 6, 1.0);
    let ship = new(world, SHIP, sea_1);
    board(world, ship, road_4, 50, 1.0);
    let ship = new(world, SHIP, sea_2);
    board(world, ship, road_2, 3, 1.0);
    board(world, ship, island_2, 3, 1.0);
    let caller = new(world, SHIP, sea_1);
    board(world, caller, *coast.first()?, 1, 0.0);
    // A ship on land.
    let ship = new(world, SHIP, road_3);
    board(world, ship, road_3, 10, 0.0);
    let ship = new(world, SHIP, sea_2);
    board(world, ship, island_1, 3, 1.0);
    // From there it cannot reach anybody.
    world.walk_to(1, ship, 567.0, 53.0, false);
    Some(caller)
}

/// Everything that exists, in long rows.
fn show_everything(world: &mut World) {
    const START: f64 = 20.0;
    const STOP: f64 = 1870.0;
    const GAP: f64 = 14.0;
    let (mut x, mut z, mut longest) = (START, START, 0.0_f64);
    for name in world.kinds.all_names() {
        let Ok(kind) = world.kinds.of(&name, 1, &[]) else { continue };
        let (width, depth) = match kind.footprint {
            Some(Shape::Circle(radius)) => (radius.to_f64() * 2.0, radius.to_f64() * 2.0),
            Some(Shape::Square(width, depth)) => (width.to_f64(), depth.to_f64()),
            None => continue,
        };
        if x + width >= STOP {
            (x, z, longest) = (START, z + longest + GAP, 0.0);
        }
        if z >= STOP {
            break;
        }
        world.put_turned(x + width / 2.0, z, &name, 1, QUARTER * 1.5);
        x += width + GAP;
        longest = longest.max(depth);
    }
}

/// Tell the first player about everything that could start something on a map.
fn report(world: &mut World, events: &[Event]) {
    let mut lines = Vec::new();
    for event in events {
        lines.push(match event {
            Event::Finished(_) => "demo.finished",
            Event::Trained(_) => "demo.trained",
            Event::Queued { units: Some(_), .. } => "demo.training",
            Event::Queued { .. } => "demo.researching",
            Event::Researched(..) => "demo.researched",
            Event::Owned { .. } => "demo.owner",
            Event::Attacked { .. } => "demo.attacked",
            _ => continue,
        });
    }
    lines.dedup();
    world.events.extend(lines.into_iter().map(|line| Event::Told(ALL, line, 0)));
}
