//! Players: resources, population, diplomacy and knowledge.
use crate::fixed::{Fixed, Long};
use crate::kind::{Amounts, Word, Words};
use crate::statistics::{Entry, Statistics, add_all};
use data::node::Node;
use std::collections::{BTreeMap, BTreeSet};
use std::sync::Arc;

#[derive(Clone, Copy, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub enum State {
    Active,
    Won,
    Defeated,
}

/// How many objects of a sort a player may have.
#[derive(Clone, Debug, Default, serde::Serialize, serde::Deserialize)]
pub struct Limits {
    limits: BTreeMap<String, i32>,
    /// Every object of the class raises the limit of the sort.
    changers: Vec<(String, Word, i32)>,
    /// With all these technologies and classes the limit no longer counts.
    removers: Vec<(String, Vec<String>, Vec<Word>)>,
}

impl Limits {
    fn read(node: &Node, words: &mut Words) -> Self {
        let children = |path: &str| node.get(path).into_iter().flat_map(|n| n.children.iter()).filter(|(k, _)| !k.starts_with('@')).collect::<Vec<_>>();
        let limits = children("EntityLimits/Limits").into_iter().map(|(name, n)| (name.clone(), n.number() >> 16)).collect();
        let changers = children("EntityLimits/LimitChangers").into_iter().flat_map(|(name, n)| n.children.iter().filter(|(k, _)| !k.starts_with('@')).map(move |(class, by)| (name.clone(), class, by.number() >> 16))).map(|(name, class, by)| (name, words.number(class), by)).collect();
        let removers = children("EntityLimits/LimitRemovers").into_iter().map(|(name, n)| {
            let list = |field: &str| n.get(field).map(|t| t.tokens().map(str::to_owned).collect::<Vec<_>>()).unwrap_or_default();
            (name.clone(), list("RequiredTechs"), list("RequiredClasses").iter().map(|c| words.number(c)).collect())
        }).collect();
        Self { limits, changers, removers }
    }
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Player {
    pub name: String,
    pub civ: String,
    pub color: [u8; 3],
    pub state: State,
    pub team: Option<u8>,
    pub team_locked: bool,
    /// Towards every player: 1 ally, 0 neutral, -1 enemy.
    pub stances: Vec<i8>,
    pub resources: [Long; 4],
    /// People alive and places promised to people in training.
    pub population: i32,
    pub reserved: i32,
    pub housing: i32,
    /// Chosen before the match; some peoples and wonders change it.
    pub population_setting: i32,
    /// Given by the map for this player alone.
    pub own_population_cap: Option<i32>,
    pub most_population: i32,
    /// Training waits for more houses.
    pub training_blocked: bool,
    pub statistics: Statistics,
    /// The state every half minute.
    pub history: Vec<Entry>,
    /// Share of every resource among the goods that traders carry, in percent.
    pub trading_goods: [u8; 4],
    /// Factors on prices at the market.
    pub barter_buy: Amounts,
    pub barter_sell: Amounts,
    /// Factor on the price somebody else pays to bribe people of this player.
    pub spy_price: Fixed,
    /// Resources that come in every second.
    pub income: Amounts,
    /// Played by the computer.
    pub is_computer: bool,
    /// How well the computer plays, from 0 to 5. It also decides how fast its people work.
    pub difficulty: Option<u8>,
    /// May command everybody (cheat).
    pub controls_all: bool,
    pub cheats: BTreeSet<String>,
    pub extra_population: i32,
    pub researched: BTreeSet<String>,
    /// Technologies in any queue.
    pub in_progress: BTreeSet<String>,
    /// Finished objects for every class, in total and for every kind.
    pub class_counts: BTreeMap<Word, (u32, BTreeMap<Arc<str>, u32>)>,
    /// Objects and orders for every sort with a limit.
    pub sort_counts: BTreeMap<String, i32>,
    pub match_counts: BTreeMap<String, i32>,
    pub limits: Limits,
    pub disabled_kinds: BTreeSet<String>,
    /// What the map changes for this player: value, classes and change.
    pub house_rules: Vec<(String, String, data::modifications::Change)>,
    pub disabled_technologies: BTreeSet<String>,
    /// Auras of the people itself.
    pub own_auras: Vec<String>,
    /// Auras that work for all objects of the player and those that work for the player.
    pub global_auras: Vec<u16>,
    pub player_auras: Vec<u16>,
}

impl Player {
    pub fn new(name: &str, civ: &str) -> Self {
        Self {
            name: name.to_owned(),
            civ: civ.to_owned(),
            color: [255; 3],
            state: State::Active,
            team: None,
            team_locked: false,
            stances: Vec::new(),
            resources: [Long::int(300); 4],
            population: 0,
            reserved: 0,
            housing: 0,
            population_setting: 300,
            own_population_cap: None,
            most_population: 300,
            training_blocked: false,
            statistics: Statistics::default(),
            history: Vec::new(),
            trading_goods: [25; 4],
            barter_buy: [Fixed::ONE; 4],
            barter_sell: [Fixed::ONE; 4],
            spy_price: Fixed::ONE,
            income: [Fixed::ZERO; 4],
            is_computer: false,
            difficulty: None,
            controls_all: false,
            cheats: BTreeSet::new(),
            extra_population: 0,
            researched: BTreeSet::new(),
            in_progress: BTreeSet::new(),
            class_counts: BTreeMap::new(),
            sort_counts: BTreeMap::new(),
            match_counts: BTreeMap::new(),
            limits: Limits::default(),
            disabled_kinds: BTreeSet::new(),
            house_rules: Vec::new(),
            disabled_technologies: BTreeSet::new(),
            own_auras: Vec::new(),
            global_auras: Vec::new(),
            player_auras: Vec::new(),
        }
    }

    /// Take over what belongs to the people of this player.
    pub fn read_people(&mut self, node: &Node, words: &mut Words) {
        self.limits = Limits::read(node, words);
        self.own_auras = node.get("Auras").map(|n| n.tokens().map(str::to_owned).collect()).unwrap_or_default();
    }

    pub fn population_limit(&self) -> i32 {
        self.housing.min(self.most_population)
    }

    pub fn can_pay(&self, price: &Amounts) -> bool {
        self.resources.iter().zip(price).all(|(have, need)| have >= need)
    }

    pub fn pay(&mut self, price: &Amounts) -> bool {
        let enough = self.can_pay(price);
        if enough {
            self.resources.iter_mut().zip(price).for_each(|(have, need)| *have -= *need);
            add_all(&mut self.statistics.used, price);
        }
        enough
    }

    pub fn receive(&mut self, amounts: &Amounts) {
        add_all(&mut self.resources, amounts);
    }

    /// Give back a price that was paid before.
    pub fn refund(&mut self, price: &Amounts) {
        self.receive(price);
        self.statistics.used.iter_mut().zip(price).for_each(|(used, p)| *used -= *p);
    }

    pub fn number_of(&self, class: Word) -> u32 {
        self.class_counts.get(&class).map_or(0, |c| c.0)
    }

    pub fn count_classes(&mut self, classes: &[Word], kind: &str, sign: i32) {
        for class in classes {
            let (total, kinds) = self.class_counts.entry(*class).or_default();
            *total = total.saturating_add_signed(sign);
            let of_kind = kinds.entry(kind.into()).or_default();
            *of_kind = of_kind.saturating_add_signed(sign);
            if *of_kind == 0 {
                kinds.remove(kind);
            }
        }
    }

    pub fn count_sort(&mut self, sort: &str, by: i32) {
        if self.limits.limits.contains_key(sort) {
            *self.sort_counts.entry(sort.to_owned()).or_default() += by;
        }
    }

    /// How many of a sort are allowed at the moment; nothing means no limit.
    pub fn limit(&self, sort: &str) -> Option<i32> {
        let base = *self.limits.limits.get(sort)?;
        let removed = self.limits.removers.iter().any(|(name, technologies, classes)| name == sort && technologies.iter().all(|t| self.researched.contains(t)) && classes.iter().all(|c| self.number_of(*c) > 0));
        (!removed).then(|| base + self.limits.changers.iter().filter(|(name, ..)| name == sort).map(|(_, class, by)| self.number_of(*class) as i32 * by).sum::<i32>())
    }

    pub fn has_room_for(&self, sort: &str, count: i32) -> bool {
        self.limit(sort).is_none_or(|limit| self.sort_counts.get(sort).copied().unwrap_or(0) + count <= limit)
    }
}
