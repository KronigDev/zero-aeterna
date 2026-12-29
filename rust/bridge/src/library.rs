//! Everything about peoples, units, buildings and technologies without a match: for the tree of buildings,
//! the lexicon and the menus.
use crate::facts;
use data::modifications::Requirement;
use godot::prelude::*;
use sim::fixed::Fixed;
use sim::ground::Ground;
use sim::kind::Kind;
use sim::kinds::Kinds;
use sim::players::Player;
use sim::setup;
use sim::world::World;
use std::collections::{BTreeMap, BTreeSet, VecDeque};
use std::path::PathBuf;

const PHASES: [&str; 3] = ["phase_village", "phase_town", "phase_city"];

#[derive(GodotClass)]
#[class(init, base = RefCounted)]
struct Library {
    /// A tiny world in which every people has a player.
    world: Option<World>,
    base: Base<RefCounted>,
}

fn is_phase(name: &str, phase: &str) -> bool {
    name == phase || name.strip_prefix(phase).is_some_and(|rest| rest.starts_with('_'))
}

/// The first phase in which a condition can be fulfilled.
fn phase(requirement: &Requirement, civ: &str, world: &World, deep: u8) -> i64 {
    (0..3).find(|reached| {
        requirement.is_met(civ, &|r| match r {
            Requirement::Tech(name) => match PHASES.iter().position(|p| is_phase(name, p)) {
                Some(at) => at <= *reached,
                None => deep == 0 || world.kinds.technologies.get(name).is_none_or(|t| phase(&t.requirement, civ, world, deep - 1) <= *reached as i64),
            },
            Requirement::NotTech(_) => false,
            _ => true,
        })
    }).unwrap_or(0) as i64
}

impl Library {
    fn number(&self, civ: &str) -> u8 {
        self.world.as_ref().and_then(|w| w.players.iter().position(|p| p.civ == civ)).unwrap_or(0) as u8
    }
}

/// Names of what somebody trains, builds and researches; technologies that exclude each other are joined by a bar.
fn abilities(world: &mut World, kind: &Kind, civ: &str) -> [Vec<String>; 4] {
    let mut resolve = |names: &[String]| world.resolve(names, civ, &kind.civ);
    let trains = kind.trainer.as_ref().map(|t| resolve(&t.kinds)).unwrap_or_default();
    let builds = kind.builder.as_ref().map(|(_, names)| resolve(names)).unwrap_or_default();
    let upgrades = resolve(&kind.arms.upgrades.iter().map(|u| u.kind.clone()).collect::<Vec<_>>());
    let all = &world.kinds.technologies;
    let mut research: Vec<String> = Vec::new();
    for name in kind.researcher.iter().flat_map(|r| &r.technologies) {
        let own = name.replace("{civ}", civ);
        let name = if all.contains_key(&own) { own } else { name.replace("{civ}", "generic") };
        let Some(technology) = all.get(&name).filter(|t| t.requirement.is_met(civ, &|_| true)) else { continue };
        let entry = technology.choice.as_ref().map_or(name, |(a, b)| format!("{a}|{b}"));
        if !research.contains(&entry) {
            research.push(entry);
        }
    }
    [trains, builds, research, upgrades]
}

fn texts(names: &[String]) -> PackedStringArray {
    names.iter().map(GString::from).collect()
}

#[godot_api]
impl Library {
    #[func]
    fn load(&mut self, data: GString) -> GString {
        let root = PathBuf::from(data.to_string()).join("simulation");
        let result = (|| -> Result<World, String> {
            let mut players = vec![Player::new("Gaia", "gaia")];
            players.extend(setup::peoples(&root)?.iter().map(|civ| Player::new(civ, civ)));
            Ok(World::new(Kinds::new(&root)?, Ground::new(16, vec![1000; 17 * 17], Fixed::ZERO, false), players))
        })();
        match result {
            Ok(world) => {
                self.world = Some(world);
                GString::new()
            }
            Err(problem) => GString::from(&problem),
        }
    }

    /// Facts about a unit or building as a people has it at the start of a match, with everything it trains, builds and researches.
    #[func]
    fn kind(&mut self, name: GString, civ: GString) -> VarDictionary {
        let (name, civ) = (name.to_string(), civ.to_string());
        let player = self.number(&civ);
        let Some(world) = &mut self.world else { return VarDictionary::new() };
        let mut facts = facts::kind(world, &name, player);
        let Ok(kind) = world.kinds.of(&name, player, &[]) else { return facts };
        let [trains, builds, research, upgrades] = abilities(world, &kind, &civ);
        facts.set("trains", &texts(&trains));
        facts.set("builds", &texts(&builds));
        facts.set("research", &texts(&research));
        facts.set("changes_to", &texts(&upgrades));
        facts.set("phase", phase(&kind.requirement, &civ, world, 4));
        if let Some(node) = world.kinds.node(&name) {
            let read = |path: &str| GString::from(node.text_at(path).unwrap_or_default());
            facts.set("history", &read("Identity/History"));
            facts.set("rank", &read("Identity/Rank"));
        }
        facts
    }

    #[func]
    fn technology(&self, name: GString, civ: GString) -> VarDictionary {
        let (name, civ) = (name.to_string(), civ.to_string());
        let Some(world) = &self.world else { return VarDictionary::new() };
        let mut facts = facts::technology(world, &name, self.number(&civ), None);
        if let Some(technology) = world.kinds.technologies.get(&name) {
            facts.set("phase", phase(&technology.requirement, &civ, world, 4));
        }
        facts
    }

    /// Everything a people can have: for buildings, units and technologies the names of who makes them.
    #[func]
    fn tree(&mut self, civ: GString, start: PackedStringArray) -> VarDictionary {
        let civ = civ.to_string();
        let player = self.number(&civ);
        let Some(world) = &mut self.world else { return VarDictionary::new() };
        let mut found: [BTreeMap<String, Vec<String>>; 3] = Default::default();
        let mut order: [Vec<String>; 3] = Default::default();
        let mut open: VecDeque<String> = start.as_slice().iter().map(GString::to_string).collect();
        let mut seen: BTreeSet<String> = open.iter().cloned().collect();
        for name in &open {
            let at = usize::from(!name.starts_with("structures/"));
            order[at].push(name.clone());
            found[at].insert(name.clone(), Vec::new());
        }
        while let Some(name) = open.pop_front() {
            let Ok(kind) = world.kinds.of(&name, player, &[]) else { continue };
            let [trains, builds, research, upgrades] = abilities(world, &kind, &civ);
            for (at, list) in [(1, trains), (0, builds), (2, research), (usize::from(!name.starts_with("structures/")), upgrades)] {
                let single: Vec<String> = if at == 2 { list.iter().flat_map(|l| l.split('|')).map(str::to_owned).collect() } else { list };
                for made in single {
                    let makers = found[at].entry(made.clone()).or_insert_with(|| {
                        order[at].push(made.clone());
                        Vec::new()
                    });
                    if !makers.contains(&name) {
                        makers.push(name.clone());
                    }
                    if at != 2 && seen.insert(made.clone()) {
                        open.push_back(made);
                    }
                }
            }
        }
        let mut result = VarDictionary::new();
        for ((name, found), order) in ["buildings", "units", "technologies"].into_iter().zip(&found).zip(&order) {
            let mut list = VarDictionary::new();
            for made in order {
                list.set(&**made, &texts(&found[made]));
            }
            result.set(name, &list);
        }
        result
    }
}
