//! A single attack from the first plan to the last fight: which units it needs, how they get together and march.
use crate::army::middle_of;
use crate::classes::Class::{self, *};
use crate::common::{News, Request};
use crate::computer::Computer;
use crate::config::Difficulty;
use crate::facts::is_siege;
use crate::game::{Game, progress};
use crate::headquarters::Trait::{self, Costs, Gathers, SiegeStrength, Strength};
use crate::notes::{FREE, Role, Subrole};
use crate::place::Place;
use crate::plans::Wishes;
use crate::queues::QueueName;
use crate::regions::Region;
use crate::targets::Way;
use serde::{Deserialize, Serialize};
use sim::arms::Stance;
use sim::kind::Kind;
use sim::obstacles::Id;
use sim::world::{GAIA, Object};
use std::collections::BTreeMap;

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
pub enum AttackKind {
    /// Early and small, against buildings that are not defended.
    Rush,
    /// Quick, against a single target.
    Raid,
    Normal,
    /// With champions, heroes and siege engines.
    Huge,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Stage {
    Preparing,
    /// All units bring back what they carry and gather.
    Completing,
    Walking,
    Transporting,
    Arrived,
    Fighting,
}

/// How far the preparation is.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Preparation {
    Failed,
    GoesOn,
    IsReady,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
enum SiegeState {
    Unknown,
    NobodyTrains,
    Added,
}

/// One sort of units in an attack.
struct Sort {
    name: &'static str,
    /// Its units have all of these classes.
    classes: &'static [Class],
    priority: f64,
    least: i32,
    wanted: i32,
    batch: i32,
    traits: &'static [Trait],
}

const fn sort(name: &'static str, classes: &'static [Class], priority: f64, sizes: [i32; 3], traits: &'static [Trait]) -> Sort {
    Sort { name, classes, priority, least: sizes[0], wanted: sizes[1], batch: sizes[2], traits }
}

const GATHERING_SOLDIERS: &[Trait] = &[Gathers(1.0), Strength(1.6), Costs(0.3, 2), Costs(0.3, 3)];

const RUSH: &[Sort] = &[
    sort("Infantry", &[Infantry], 1.0, [10, 20, 2], &[Strength(1.0), Costs(0.5, 2), Costs(0.6, 3)]),
    sort("FastMoving", &[FastMoving, CitizenSoldier], 1.0, [2, 4, 2], &[Strength(1.0)]),
];
const RAID: &[Sort] = &[sort("FastMoving", &[FastMoving, CitizenSoldier], 1.0, [3, 4, 2], &[Strength(1.0)])];
const NORMAL: &[Sort] = &[
    sort("RangedInfantry", &[Infantry, Ranged], 1.0, [6, 16, 3], GATHERING_SOLDIERS),
    sort("MeleeInfantry", &[Infantry, Melee], 1.0, [6, 16, 3], GATHERING_SOLDIERS),
    sort("FastMoving", &[FastMoving, CitizenSoldier], 1.0, [2, 6, 2], &[Strength(1.0)]),
];
const HUGE: &[Sort] = &[
    sort("RangedInfantry", &[Infantry, Ranged, CitizenSoldier], 0.7, [5, 20, 5], &[Strength(3.0)]),
    sort("MeleeInfantry", &[Infantry, Melee, CitizenSoldier], 0.7, [5, 20, 5], &[Strength(3.0)]),
    sort("ChampRangedInfantry", &[Infantry, Ranged, Champion], 1.0, [3, 18, 3], &[Strength(3.0)]),
    sort("ChampMeleeInfantry", &[Infantry, Melee, Champion], 1.0, [3, 18, 3], &[Strength(3.0)]),
    sort("RangedFastMoving", &[FastMoving, Ranged, CitizenSoldier], 0.7, [4, 20, 4], &[Strength(2.0)]),
    sort("MeleeFastMoving", &[FastMoving, Melee, CitizenSoldier], 0.7, [4, 20, 4], &[Strength(2.0)]),
    sort("ChampRangedFastMoving", &[FastMoving, Ranged, Champion], 1.0, [3, 15, 3], &[Strength(3.0)]),
    sort("ChampMeleeFastMoving", &[FastMoving, Melee, Champion], 1.0, [3, 15, 3], &[Strength(2.0)]),
    sort("Hero", &[Hero], 1.0, [0, 1, 1], &[Strength(2.0)]),
];
/// Attacks take turns with these. Numbers do not matter here, because they depend on the difficulty.
const SIEGE: &[Sort] = &[
    sort("Siege", &[Siege, Melee], 1.0, [0, 0, 0], &[SiegeStrength(3.0)]),
    sort("Siege", &[Siege, Ranged], 1.0, [0, 0, 0], &[SiegeStrength(3.0)]),
    sort("Siege", &[Elephant, Melee], 1.0, [0, 0, 0], &[SiegeStrength(3.0)]),
];

impl AttackKind {
    fn sorts(self) -> &'static [Sort] {
        match self {
            Self::Rush => RUSH,
            Self::Raid => RAID,
            Self::Normal => NORMAL,
            Self::Huge => HUGE,
        }
    }

    fn priority(self) -> f64 {
        match self {
            Self::Rush => 250.0,
            Self::Raid => 150.0,
            Self::Normal => 70.0,
            Self::Huge => 90.0,
        }
    }

    /// Ships that should be there to carry the units.
    fn ships(self) -> f64 {
        match self {
            Self::Rush | Self::Raid => 1.0,
            Self::Normal => 3.0,
            Self::Huge => 5.0,
        }
    }
}

/// How many units of one sort an attack needs.
#[derive(Clone, Debug, Serialize, Deserialize)]
struct Part {
    /// Number of the sort; the siege engines follow after all others.
    sort: usize,
    least: i32,
    wanted: i32,
    batch: i32,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Attack {
    pub id: i32,
    pub kind: AttackKind,
    pub stage: Stage,
    /// It starts with whoever is there, for example to help an ally.
    pub is_forced: bool,
    /// An ally has asked for it, so that they need not be asked for help.
    pub is_requested: bool,
    pub enemy: Option<u8>,
    pub target: Option<Id>,
    pub target_place: Place,
    /// It ends with this target.
    pub only_target: Option<Id>,
    pub rally: Place,
    /// The water that has to be crossed.
    pub sea: Option<Region>,
    ships: usize,
    parts: Vec<Part>,
    /// Without a town it takes everybody it can get.
    trains: bool,
    siege: SiegeState,
    deadline: f64,
    /// The rest of the way, the next place first.
    path: Option<Vec<Place>>,
    /// Where the middle of the units is, if anybody is outside of ships, and where it was before.
    pub place: Option<Place>,
    last_place: Place,
    old_place: Place,
    /// Walls are in the way.
    pub is_blocked: bool,
    pub is_starting: bool,
    pub to_check: Vec<Id>,
}

impl Attack {
    pub fn is_started(&self) -> bool {
        !matches!(self.stage, Stage::Preparing | Stage::Completing)
    }

    fn sort(&self, part: &Part) -> &'static Sort {
        let sorts = self.kind.sorts();
        sorts.get(part.sort).unwrap_or_else(|| &SIEGE[part.sort - sorts.len()])
    }

    pub fn describe_parts(&self) -> String {
        self.parts.iter().map(|part| format!("{} {}-{} ", self.sort(part).name, part.least, part.wanted)).collect()
    }

    fn queues(&self) -> [QueueName; 3] {
        [QueueName::Attack(self.id), QueueName::AttackChampions(self.id), QueueName::AttackSiege(self.id)]
    }

    /// Start as soon as possible with the units that are there.
    pub fn force(&mut self) {
        for part in &mut self.parts {
            (part.least, part.wanted) = (0, 0);
        }
        self.is_forced = true;
    }

    pub fn forget_target(&mut self) {
        self.target = None;
    }
}

fn belongs(g: &Game, kind: &Kind, sort: &Sort) -> bool {
    g.is_all(kind, sort.classes)
}

impl Computer {
    /// Everybody who takes part in an attack.
    pub fn attackers<'a>(&self, g: &Game<'a>, attack: i32) -> Vec<&'a Object> {
        g.my_units().filter(|u| self.notes[u.id].plan == Some(attack)).collect()
    }

    /// Plan an attack. Raids know their target from the beginning. Fails if there is nobody or no way.
    pub fn plan_attack(&mut self, g: &Game, id: i32, kind: AttackKind, target: Option<&Object>, only_target: Option<Id>) -> Option<Attack> {
        // The first town of every piece of land.
        let mut starts: BTreeMap<Region, Place> = BTreeMap::new();
        let mut rally = None;
        for anchor in self.bases.towns().filter_map(|b| g.object(b.anchor?)) {
            let Some(place) = g.at(anchor) else { continue };
            let land = g.land_of(anchor);
            rally.get_or_insert((place, land));
            starts.entry(land).or_insert(place);
        }
        if rally.is_none() {
            let anybody = g.my_structures().chain(g.my_units()).find_map(|o| Some((g.at(o)?, g.land_of(o))));
            rally = anybody;
            starts.extend(anybody.map(|(place, land)| (land, place)));
        }
        let (mut rally, land) = rally?;
        let mut sea = None;
        if self.hq.is_naval {
            let all = g.players().chain([GAIA]).filter(|p| g.is_enemy(*p)).flat_map(|p| g.structures_of(p));
            for building in all.filter(|o| target.is_none_or(|t| t.id == o.id)) {
                if g.at(building).is_none() {
                    continue;
                }
                let there = g.land_of(building);
                if let Some(start) = starts.get(&there) {
                    (sea, rally) = (None, *start);
                    break;
                }
                if sea.is_none() {
                    sea = g.common.regions.sea_between(land, there);
                    match sea {
                        Some(sea) => self.set_least_transports(sea, 1),
                        None if target.is_some() => return None,
                        None => {}
                    }
                }
            }
        }
        let attack = Attack {
            id,
            kind,
            stage: Stage::Preparing,
            is_forced: false,
            is_requested: false,
            enemy: target.map(|t| t.owner),
            target: target.map(|t| t.id),
            target_place: target.and_then(|t| g.at(t)).unwrap_or_default(),
            only_target,
            rally,
            sea,
            ships: (self.config.scale * kind.ships()).ceil() as usize,
            parts: self.sizes(kind),
            trains: self.hq.can_build_units,
            siege: SiegeState::Unknown,
            deadline: 0.0,
            path: None,
            place: None,
            last_place: Place::default(),
            old_place: Place::default(),
            is_blocked: false,
            is_starting: false,
            to_check: Vec::new(),
        };
        Some(attack)
    }

    /// Sizes of all parts of an attack, a little different every time and smaller for easy opponents.
    fn sizes(&mut self, kind: AttackKind) -> Vec<Part> {
        let mut variation = self.dice.between(0.8, 1.2);
        let is_very_easy = self.config.difficulty < Difficulty::Easy;
        if is_very_easy {
            variation *= 0.2;
        } else if self.config.difficulty < Difficulty::Medium {
            variation *= 0.6;
        }
        let rush_size = self.attacks.next_rush_size().filter(|_| kind == AttackKind::Rush);
        let scale = self.config.scale;
        let part = |(number, sort): (usize, &Sort)| {
            let size = if number == 0 { rush_size.unwrap_or(sort.wanted) } else { sort.wanted };
            let wanted = (variation * f64::from(size)).ceil() as i32;
            let least = if is_very_easy { sort.least.min(2) } else { sort.least }.min(wanted);
            let scaled = |size: i32| (scale * f64::from(size)).ceil() as i32;
            Part { sort: number, least: scaled(least), wanted: scaled(wanted), batch: if is_very_easy { least } else { sort.batch } }
        };
        if self.hq.can_build_units { kind.sorts().iter().enumerate().map(part).collect() } else { Vec::new() }
    }

    pub fn create_attack_queues(&mut self, attack: &Attack) {
        let factor = match self.config.difficulty {
            d if d < Difficulty::Easy => 0.4,
            d if d < Difficulty::Medium => 0.8,
            _ => 1.0,
        };
        let priority = attack.kind.priority() * factor;
        for (queue, priority) in attack.queues().into_iter().zip([priority, priority + 1.0, priority]) {
            self.queues.create(queue, priority);
        }
    }

    fn remove_attack_queues(&mut self, attack: &Attack) {
        for queue in attack.queues() {
            self.queues.remove(queue);
        }
    }

    fn empty_attack_queues(&mut self, attack: &Attack) {
        for queue in attack.queues() {
            self.queues[queue].plans.clear();
        }
    }

    // Preparation

    /// Collect units for an attack and find out whether it can start.
    pub fn prepare_attack(&mut self, g: &Game, attack: &mut Attack) -> Preparation {
        if attack.stage == Stage::Completing {
            if attack.enemy.is_some() && attack.target.is_some_and(|id| g.object(id).is_some()) {
                let units = self.attackers(g, attack.id);
                let is_travelling = units.iter().any(|u| self.notes[u.id].journey.is_some());
                let is_busy = || units.iter().any(|u| u.orders.list.iter().any(|order| order.forced));
                // Whoever cannot get to the others must not stop the attack.
                return if is_travelling || g.now < attack.deadline && is_busy() { Preparation::GoesOn } else { Preparation::IsReady };
            }
            attack.stage = Stage::Preparing;
            attack.forget_target();
            self.create_attack_queues(attack);
        }
        if attack.sea.is_some_and(|sea| self.transports_on(g, sea).is_empty()) {
            return Preparation::GoesOn;
        }
        // Raids that were started for a certain purpose have all the units they need.
        if attack.kind != AttackKind::Raid || !attack.is_forced {
            self.assign_units(g, attack);
        }
        if attack.kind != AttackKind::Raid && let Some(raid) = self.attacks.raid_in_preparation() {
            self.hand_over_to_raid(g, attack.id, raid);
        }
        let units = self.attackers(g, attack.id);
        if self.played.is_multiple_of(5) && units.iter().any(|u| is_siege(&g.common.classes, &u.kind)) {
            let enemies: Vec<u8> = g.players().filter(|p| g.is_enemy(*p) && g.is_active(*p)).collect();
            let count: usize = enemies.iter().map(|p| g.common.units[*p as usize].len()).sum();
            if !enemies.is_empty() && units.len() > 20 + 2 * count {
                attack.force();
            }
        }
        let has = |part: &Part, size: i32| units.iter().filter(|u| belongs(g, &u.kind, attack.sort(part))).count() as i32 >= size;
        let can_start = attack.parts.iter().all(|part| has(part, part.least));
        let most = g.player().most_population;
        if most - g.population() < 5 {
            // There is no room for more units.
            let least = 16 - if most < 300 { 8 * (300 - most) / 300 } else { 0 };
            if !can_start && units.len() as i32 <= least {
                return Preparation::Failed;
            }
            self.empty_attack_queues(attack);
        } else {
            let must_start = if attack.trains {
                let is_almost_built = || attack.kind == AttackKind::Raid && attack.target.and_then(|id| g.object(id)).and_then(progress).is_some_and(|p| p > 50.0);
                attack.parts.iter().all(|part| has(part, part.wanted)) || can_start && is_almost_built()
            } else {
                !units.is_empty()
            };
            if !must_start {
                if attack.trains {
                    if attack.siege == SiegeState::Unknown || attack.siege == SiegeState::NobodyTrains && self.played.is_multiple_of(5) {
                        self.add_siege_engines(g, attack);
                    }
                    self.train_attackers(g, attack);
                    if attack.parts.is_empty() {
                        return Preparation::Failed;
                    }
                }
                return Preparation::GoesOn;
            }
            if self.trainings.iter().any(|t| t.wishes.plan == Some(attack.id)) {
                self.empty_attack_queues(attack);
                return Preparation::GoesOn;
            }
        }
        self.gather_attackers(g, attack)
    }

    /// Everybody is there: choose the target and let all units come together.
    fn gather_attackers(&mut self, g: &Game, attack: &mut Attack) -> Preparation {
        attack.stage = Stage::Completing;
        if attack.target.is_none() && !self.choose_target(g, attack) {
            return Preparation::Failed;
        }
        if attack.sea.is_none() {
            self.find_path(g, attack, false);
        }
        attack.deadline = match attack.kind {
            AttackKind::Raid if attack.is_forced => 0.0,
            AttackKind::Raid => g.now + 20.0,
            _ if attack.kind == AttackKind::Rush || attack.is_forced => g.now + 40.0,
            _ => g.now + 60.0,
        };
        if attack.kind != AttackKind::Raid && !attack.is_requested && let Some(against) = attack.enemy {
            // Maybe allies can help.
            self.requests.push(Request::Attack { against });
            self.announce_attack_request(against);
        }
        let land = g.common.regions.land_at(attack.rally);
        for unit in self.attackers(g, attack.id) {
            if self.attacks.stop_bombing(unit.id) {
                self.stop(unit.id);
            }
            let note = self.notes.edit(unit.id);
            if note.journey.is_some() || note.transports.is_some() {
                note.plan = Some(FREE);
                continue;
            }
            (note.role, note.subrole) = (Some(Role::Attack), Some(Subrole::Completing));
            let delivers = self.deliver_carried(g, unit);
            let from = g.land_of(unit);
            if from != land {
                self.require_transport(g, unit, from, land, attack.rally);
            } else if delivers {
                self.walk_next(unit.id, attack.rally);
            } else {
                self.walk_near(g, unit.id, attack.rally, 0.0, 15.0);
            }
        }
        self.remove_attack_queues(attack);
        Preparation::GoesOn
    }

    fn add_siege_engines(&mut self, g: &Game, attack: &mut Attack) {
        let possible = self.trainable_units(g, |kind| SIEGE.iter().any(|sort| belongs(g, kind, sort)));
        let is_trained = |number: &usize| possible.iter().any(|kind| belongs(g, kind, &SIEGE[*number]));
        let Some(number) = (0..SIEGE.len()).map(|n| (attack.id as usize + n) % SIEGE.len()).find(is_trained) else {
            attack.siege = SiegeState::NobodyTrains;
            return;
        };
        attack.siege = SiegeState::Added;
        let (level, is_huge) = (self.config.difficulty.number(), attack.kind == AttackKind::Huge);
        let size = match (self.config.difficulty < Difficulty::Medium, is_huge) {
            (true, true) => level.max(1.0),
            (false, true) => level + 1.0,
            (_, false) => (level - 1.0).max(0.0),
        };
        let wanted = ((self.config.scale * size).round() as i32).max(i32::from(is_huge));
        if wanted > 0 {
            attack.parts.push(Part { sort: attack.kind.sorts().len() + number, least: 0, wanted, batch: wanted.min(2) });
            self.empty_attack_queues(attack);
        }
    }

    /// Order units for the part of the attack that is farthest from being complete.
    fn train_attackers(&mut self, g: &Game, attack: &mut Attack) {
        let units = self.attackers(g, attack.id);
        let mut first: Option<(f64, usize)> = None;
        for (at, part) in attack.parts.iter().enumerate() {
            let sort = attack.sort(part);
            let is_meant = |wishes: &Wishes| wishes.plan == Some(attack.id) && wishes.squad.as_deref() == Some(sort.name);
            let trained: i32 = self.trainings.iter().filter(|t| is_meant(&t.wishes)).map(|t| t.count).sum();
            let ordered: i32 = attack.queues().iter().flat_map(|q| &self.queues[*q].plans).filter(|p| is_meant(&p.wishes)).map(|p| p.count).sum();
            let there = units.iter().filter(|u| belongs(g, &u.kind, sort)).count() as i32;
            let count = trained + ordered + there;
            let rank = f64::from(count) / f64::from(part.wanted) - sort.priority;
            if count < part.wanted && first.is_none_or(|(least, _)| rank < least) {
                first = Some((rank, at));
            }
        }
        let Some((_, at)) = first else { return };
        let (sort, batch) = (attack.sort(&attack.parts[at]), attack.parts[at].batch);
        let queue = if matches!(sort.name, "Siege" | "Hero") {
            QueueName::AttackSiege(attack.id)
        } else if sort.classes.contains(&Champion) {
            QueueName::AttackChampions(attack.id)
        } else {
            QueueName::Attack(attack.id)
        };
        if self.queues[queue].plans.len() > 5 {
            return;
        }
        let kind = if sort.classes == [Hero] {
            let heroes = self.trainable_units(g, |kind| belongs(g, kind, sort));
            self.best_of(g, sort.traits, heroes)
        } else {
            self.best_unit(g, sort.traits, |kind| belongs(g, kind, sort))
        };
        let Some(kind) = kind else {
            // Nobody trains them, so it has to work without.
            attack.parts.remove(at);
            return;
        };
        let role = if g.is(&kind, CitizenSoldier) { Role::Worker } else { Role::Attack };
        let wishes = Wishes { plan: Some(attack.id), squad: Some(sort.name.to_owned()), base: Some(0), role: Some(role), ..Wishes::default() };
        let plan = self.unit_plan(g, &kind.name, wishes, batch, batch);
        self.queues[queue].add(plan);
    }

    /// Take everybody who has nothing better to do.
    fn assign_units(&mut self, g: &Game, attack: &Attack) {
        let is_overseas = attack.sea.is_some();
        if !attack.trains {
            for unit in g.my_units() {
                if !self.notes[unit.id].protects_ally {
                    self.assign_unit(g, unit, attack.id, is_overseas);
                }
            }
            return;
        }
        if attack.kind == AttackKind::Raid {
            // Everybody who is fast except for two hunters.
            let fast: Vec<&Object> = g.my_units().filter(|u| g.is(&u.kind, FastMoving) && self.is_available(g, u, is_overseas)).collect();
            for unit in fast.into_iter().skip(2) {
                self.notes.edit(unit.id).plan = Some(attack.id);
            }
            return;
        }
        for unit in g.my_units() {
            let is_soldier = !g.is_any(&unit.kind, &[Ship, Support]) && !unit.kind.arms.attacks.is_empty();
            if self.notes[unit.id].role.is_none() && is_soldier || self.notes[unit.id].plan == Some(FREE) {
                self.assign_unit(g, unit, attack.id, is_overseas);
            }
        }
        if self.config.difficulty > Difficulty::Easy {
            self.assign_workers(g, attack);
        }
    }

    /// Take soldiers who work: for a rush all but a few, otherwise only those who are idle if there are many.
    fn assign_workers(&mut self, g: &Game, attack: &Attack) {
        let is_rush = attack.kind == AttackKind::Rush;
        let enemies = g.players().filter(|p| g.is_enemy(*p) && g.is_active(*p)).count() as f64;
        let kept = if is_rush { 8.0 } else { 6.0 + 4.0 * enemies + 8.0 * self.config.personality.defensive };
        let kept = (self.config.scale * kept).round() as i32;
        let (mut count, mut in_base) = (0, BTreeMap::<i32, i32>::new());
        for unit in g.my_units().filter(|u| g.is(&u.kind, CitizenSoldier)) {
            let Some(base) = self.notes[unit.id].base.filter(|base| *base != 0) else { continue };
            if self.notes[unit.id].role != Some(Role::Worker) || !self.is_available(g, unit, attack.sea.is_some()) {
                continue;
            }
            count += 1;
            let here = in_base.entry(base).or_default();
            *here += 1;
            if count > kept && *here >= 5 && (is_rush || self.notes[unit.id].subrole == Some(Subrole::Idle)) {
                self.notes.edit(unit.id).plan = Some(attack.id);
            }
        }
    }

    fn assign_unit(&mut self, g: &Game, unit: &Object, attack: i32, is_overseas: bool) {
        if self.is_available(g, unit, is_overseas) {
            self.notes.edit(unit.id).plan = Some(attack);
        }
    }

    pub fn is_available(&self, g: &Game, unit: &Object, is_overseas: bool) -> bool {
        let note = &self.notes[unit.id];
        let is_free = note.plan.is_none_or(|plan| plan == FREE) && note.journey.is_none() && note.transports.is_none();
        g.at(unit).is_some() && is_free && !(self.victory.is_critical(unit.id) && (is_overseas || g.health_share(unit) < 0.8))
    }

    /// Raids get the riders of other attacks, one each time.
    fn hand_over_to_raid(&mut self, g: &Game, from: i32, raid: i32) {
        let is_suitable = |u: &&Object| g.at(u).is_some() && self.notes[u.id].journey.is_none() && g.is_any(&u.kind, &[FastMoving, CitizenSoldier]);
        if let Some(unit) = self.attackers(g, from).into_iter().find(is_suitable) {
            self.notes.edit(unit.id).plan = Some(raid);
        }
    }

    // The way

    /// Find the way from the place where all meet to the target. The place moves to the border of the own land.
    fn find_path(&mut self, g: &Game, attack: &mut Attack, keeps_rally: bool) {
        let Some(target) = attack.target.and_then(|id| g.object(id)) else { return };
        if g.common.regions.land_at(attack.rally) != g.land_of(target) {
            return;
        }
        let mut path = vec![attack.rally];
        path.extend(self.way(g, attack.rally, attack.target_place, Way::Wide).into_iter().rev());
        path.push(attack.target_place);
        if !keeps_rally && let Some(at) = path.iter().position(|place| g.owner_of_land(*place) != g.me) {
            let start = match at {
                0 => 0,
                2.. if self.is_dangerous(g, path[at - 1], 20.0) => at - 2,
                _ => at - 1,
            };
            attack.rally = path[start];
            path.drain(..start);
        }
        attack.path = Some(path);
    }

    /// Send everybody on the way. Fails if there is none.
    pub fn start_attack(&mut self, g: &Game, attack: &mut Attack) -> bool {
        let has_target = attack.enemy.is_some() && attack.target.is_some_and(|id| g.object(id).is_some());
        if !has_target && !self.choose_target(g, attack) {
            return false;
        }
        self.remove_attack_queues(attack);
        let units = self.attackers(g, attack.id);
        for unit in &units {
            self.notes.edit(unit.id).subrole = Some(Subrole::Walking);
            let stance = if unit.kind.arms.pack.is_some() { Stance::Standground } else { Stance::Aggressive };
            if unit.fight.stance != stance {
                self.set_stance(unit.id, stance);
            }
        }
        let from = g.common.regions.land_at(attack.rally);
        let Some(target) = attack.target.and_then(|id| g.object(id)) else { return false };
        let to = g.land_of(target);
        if from == to {
            if attack.path.is_none() {
                self.find_path(g, attack, true);
            }
            let Some(first) = attack.path.as_ref().and_then(|path| path.first().copied()) else { return false };
            (attack.sea, attack.stage) = (None, Stage::Walking);
            for unit in units {
                self.walk_near(g, unit.id, first, 0.0, 15.0);
            }
            return true;
        }
        attack.sea = g.common.regions.sea_between(from, to);
        if attack.sea.is_none() {
            return false;
        }
        attack.stage = Stage::Transporting;
        for unit in units {
            self.require_transport(g, unit, from, to, attack.target_place);
        }
        true
    }

    /// Lead an attack. Returns whether it goes on.
    pub fn lead_attack(&mut self, g: &Game, attack: &mut Attack, news: &[&News]) -> bool {
        let units = self.attackers(g, attack.id);
        if units.is_empty() {
            return false;
        }
        attack.place = middle_of(units.iter().filter_map(|u| g.at(u)));
        if attack.stage == Stage::Transporting {
            self.wait_for_ships(g, attack, &units, news);
        }
        let Some(place) = attack.place else { return true };
        if attack.stage == Stage::Walking && !self.march(g, attack, &units, place, news) {
            return false;
        }
        if attack.stage == Stage::Arrived {
            (attack.stage, attack.is_starting) = (Stage::Fighting, true);
            for unit in &units {
                self.stop(unit.id);
                self.notes.edit(unit.id).subrole = Some(Subrole::Attacking);
            }
            if attack.kind == AttackKind::Rush && let Some(target) = self.nearest_target(g, attack, place, None) {
                (attack.target, attack.target_place) = (Some(target.id), g.at(target).unwrap_or(attack.target_place));
            }
        }
        if attack.stage == Stage::Fighting {
            if !self.renew_target(g, attack, place) {
                return false;
            }
            self.fight_on(g, attack, &units, news);
        }
        attack.last_place = place;
        true
    }

    fn wait_for_ships(&mut self, g: &Game, attack: &mut Attack, units: &[&Object], news: &[&News]) {
        if units.iter().all(|u| self.notes[u.id].journey.is_none()) {
            attack.stage = Stage::Arrived;
            return;
        }
        // Whoever has already landed fights back.
        let attacker = news.iter().find_map(|item| match item {
            News::Attacked { target, attacker, .. } if units.iter().any(|u| u.id == *target) => g.object(*attacker),
            _ => None,
        });
        let Some(attacker) = attacker else { return };
        for unit in units.iter().filter(|u| g.is_idle(u)) {
            if self.notes[unit.id].journey.is_none() && self.can_fight(g, unit, attacker) {
                self.fight(g, unit, attacker);
            }
        }
    }

    /// Walk from corner to corner. Returns whether the attack goes on.
    fn march(&mut self, g: &Game, attack: &mut Attack, units: &[&Object], place: Place, news: &[&News]) -> bool {
        let (mut attacks, mut by_units) = (0, 0);
        for item in news {
            let News::Attacked { target, attacker, .. } = item else { continue };
            if units.iter().any(|u| u.id == *target) && let Some(attacker) = g.object(*attacker).filter(|o| o.owner != GAIA || attack.enemy == Some(GAIA)) {
                attacks += 1;
                by_units += i32::from(g.is(&attacker.kind, Unit));
            }
        }
        let is_opposed = attacks > 1 && (by_units > 0 || units.iter().any(|u| is_siege(&g.common.classes, &u.kind)));
        if is_opposed && (attack.enemy == Some(g.owner_of_land(place)) || attacks > 3) {
            attack.stage = Stage::Arrived;
            return true;
        }
        let mut path = attack.path.take().unwrap_or_default();
        if self.played.is_multiple_of(5) {
            if place.square(attack.old_place) < 10.0 && !path.is_empty() {
                // Siege engines that are stuck somewhere would keep all others waiting.
                let engines = units.iter().filter(|u| g.is(&u.kind, Siege)).filter_map(|u| Some((g.at(u)?.square(place), u.id)));
                if let Some((_, stuck)) = engines.max_by(|a, b| a.0.total_cmp(&b.0)) {
                    self.destroy(stuck);
                }
            }
            attack.old_place = place;
        }
        if place.square(attack.last_place) < 16.0 && let Some(next) = path.first().copied() {
            let walls = g.players().chain([GAIA]).filter(|p| g.is_enemy(*p)).flat_map(|p| g.structures_of(p));
            let near = walls.filter(|o| g.is_any(&o.kind, &[Palisade, Wall])).find(|o| g.at(o).is_some_and(|at| at.square(place) <= 800.0));
            if let Some(wall) = near {
                let class = if g.is(&wall.kind, Wall) { Wall } else { Palisade };
                attack.stage = Stage::Arrived;
                return units.iter().any(|u| crate::facts::can_attack_class(g, &u.kind, class));
            }
            for unit in units {
                self.walk(unit.id, next);
            }
        }
        if place.square(attack.target_place) < 10_000.0 {
            attack.stage = Stage::Arrived;
            return true;
        }
        if path.first().is_some_and(|next| next.square(place) < 1600.0) {
            path.remove(0);
            let Some(next) = path.first().copied() else {
                attack.stage = Stage::Arrived;
                return true;
            };
            for unit in units {
                self.walk_near(g, unit.id, next, 0.0, 15.0);
            }
        }
        attack.path = Some(path);
        true
    }

    // The end

    /// Let everybody go. Those who have already started walk back to a town.
    pub fn end_attack(&mut self, g: &Game, attack: &Attack) {
        let units = self.attackers(g, attack.id);
        let mut retreat = None;
        if attack.is_started() && let Some(place) = attack.place {
            let land = self.land_of_attack(g, &units, place);
            let towns = self.bases.towns().filter_map(|b| g.object(b.anchor?)).filter(|o| Some(g.land_of(o)) == land).filter_map(|o| g.at(o));
            let rally = Some(attack.rally).filter(|rally| Some(g.common.regions.land_at(*rally)) == land);
            retreat = rally.into_iter().chain(towns).min_by(|a, b| a.square(place).total_cmp(&b.square(place)));
        }
        for unit in units {
            if self.notes[unit.id].role == Some(Role::Attack) {
                self.stop(unit.id);
            }
            if let Some(retreat) = retreat {
                self.walk_near(g, unit.id, retreat, 0.0, 15.0);
            }
            self.leave_attack(g, unit.id);
        }
        self.remove_attack_queues(attack);
    }

    /// Somebody no longer takes part in an attack but could defend.
    pub fn leave_attack(&mut self, g: &Game, unit: Id) {
        if self.notes[unit].plan.is_none_or(|plan| plan < 0) {
            return;
        }
        let is_citizen = g.object(unit).is_some_and(|o| g.is(&o.kind, CitizenSoldier));
        let note = self.notes.edit(unit);
        if note.role == Some(Role::Attack) {
            (note.role, note.subrole) = (is_citizen.then_some(Role::Worker), None);
        }
        note.plan = Some(FREE);
    }

    /// Land where most of an attack is; the middle itself may be in the water.
    pub fn land_of_attack(&self, g: &Game, units: &[&Object], place: Place) -> Option<Region> {
        let near = units.iter().filter_map(|u| Some((g.at(u)?.square(place), *u))).min_by(|a, b| a.0.total_cmp(&b.0));
        near.map(|(_, unit)| g.land_of(unit))
    }

    /// React to what matters for a single attack.
    pub fn attack_news(&mut self, g: &Game, attack: &mut Attack, news: &[&News]) {
        for item in news {
            match item {
                News::Owned { id, to, .. } if attack.target == Some(*id) && g.is_ally(*to) => attack.forget_target(),
                News::Finished(id) if attack.target == Some(*id) && attack.kind == AttackKind::Raid && !attack.is_started() => attack.forget_target(),
                News::Defeated(player) if attack.enemy == Some(*player) => {
                    attack.enemy = self.choose_enemy(g, attack);
                    attack.forget_target();
                }
                News::Created(id) if attack.sea.is_some() && attack.stage == Stage::Preparing => {
                    // Enemies who build something on the own land can be reached without ships.
                    let Some(building) = g.object(*id).filter(|o| g.is(&o.kind, Structure) && g.is_enemy(o.owner) && g.at(o).is_some()) else { continue };
                    let land = g.land_of(building);
                    let towns = self.bases.towns().filter(|b| b.land == land);
                    if let Some(place) = towns.filter_map(|b| g.place_of(b.anchor?)).last() {
                        (attack.sea, attack.rally) = (None, place);
                    }
                }
                _ => {}
            }
        }
    }

    /// Find another place to start from if the target is on another piece of land. Fails if it cannot be reached at all.
    pub fn move_rally(&mut self, g: &Game, attack: &mut Attack, land: Region) -> bool {
        if g.common.regions.land_at(attack.rally) == land {
            attack.sea = None;
            return true;
        }
        let mut same: Option<(f64, Place)> = None;
        let mut other = same;
        for base in self.bases.towns() {
            let Some(place) = base.anchor.and_then(|id| g.place_of(id)) else { continue };
            let distance = place.square(attack.target_place);
            // Towns on large islands are better.
            let (best, distance) = if base.land == land { (&mut same, distance) } else { (&mut other, distance / f64::from(g.common.regions.size_of(base.land)).sqrt()) };
            if best.is_none_or(|(least, _)| distance < least) {
                *best = Some((distance, place));
            }
        }
        if let Some((_, place)) = same {
            (attack.rally, attack.sea) = (place, None);
        } else if let Some((_, place)) = other {
            attack.rally = place;
            let Some(sea) = g.common.regions.sea_between(g.common.regions.land_at(place), land) else { return false };
            attack.sea = Some(sea);
            self.set_least_transports(sea, attack.ships);
        }
        true
    }
}
