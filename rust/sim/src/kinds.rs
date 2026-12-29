//! All kinds of objects of the game, with everything that technologies and auras change about them.
use crate::kind::{Classes, Kind, Word, Words};
use data::modifications::{self, Aura, Change, Decimal, Modification, Technology};
use data::node::Node;
use data::templates::Templates;
use std::collections::{BTreeMap, HashMap};
use std::path::Path;
use std::sync::Arc;

/// One changed value for all objects with fitting classes.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Modifier {
    value: String,
    affects: Classes,
    change: Change,
}

/// Computer opponents gather, trade and build slower or faster than people. One factor for each difficulty.
const HANDICAPS: [(&str, [&str; 6]); 3] = [("ResourceGatherer/BaseSpeed", RATES), ("Trader/GainMultiplier", RATES), ("Cost/BuildTime", ["1.4", "1.25", "1.1", "1", "1", "1"])];
const RATES: [&str; 6] = ["0.42", "0.56", "0.75", "1", "1.25", "1.56"];

/// Cheat that makes everything fast.
const FAST: [(&str, &str); 5] = [("Cost/BuildTime", "0.01"), ("ResourceGatherer/BaseSpeed", "1000"), ("Pack/Time", "0.01"), ("Upgrade/Time", "0.01"), ("Researcher/TechCostMultiplier/time", "0.01")];

pub struct AuraRules {
    pub aura: Aura,
    pub affects: Classes,
    modifiers: Vec<Modifier>,
}

pub struct Kinds {
    root: std::path::PathBuf,
    templates: Templates,
    nodes: HashMap<String, Option<Arc<Node>>>,
    kinds: HashMap<String, Arc<Kind>>,
    /// Kinds changed for a player and by a sorted list of auras.
    pub(crate) changed: HashMap<(u8, String, Vec<u16>), Arc<Kind>>,
    /// What technologies and global auras change for every player.
    pub(crate) modifiers: Vec<Vec<Modifier>>,
    /// How often they have changed.
    pub(crate) versions: Vec<u32>,
    pub technologies: BTreeMap<String, Arc<Technology>>,
    pub auras: Vec<AuraRules>,
    aura_numbers: HashMap<String, u16>,
    pub words: Words,
}

fn modifiers(list: &[Modification], words: &mut Words) -> Vec<Modifier> {
    list.iter().map(|m| Modifier { value: m.value.trim_end_matches("/_string").to_owned(), affects: Classes::groups(&m.affects, words), change: m.change.clone() }).collect()
}

/// Lay changes over the values of a kind; nothing if none of them applies.
fn change(node: &Node, classes: &[Word], modifiers: &[&Modifier]) -> Option<Node> {
    let mut by_value: BTreeMap<&str, Vec<&Change>> = BTreeMap::new();
    for modifier in modifiers.iter().filter(|m| m.affects.matches(classes)) {
        by_value.entry(&modifier.value).or_default().push(&modifier.change);
    }
    let mut result: Option<Node> = None;
    for (path, changes) in by_value {
        let (component, rest) = path.split_once('/').unwrap_or((path, ""));
        if node.get(component).is_none() {
            continue;
        }
        let one = Decimal(1_000_000_000_000);
        let factor = changes.iter().fold(one, |f, c| if let Change::Multiply(by) = c { f.times(*by) } else { f });
        let extra = changes.iter().fold(Decimal(0), |e, c| if let Change::Add(more) = c { e.plus(*more) } else { e });
        let replacement = changes.iter().find_map(|c| if let Change::Replace(text) = c { Some(text) } else { None });
        let old = result.as_ref().unwrap_or(node);
        if component == "Looter" {
            // The loot depends on the victim, so only factor and extra amount are known here.
            let value = |name: &str, default| old.text_at(&format!("{path}/{name}")).and_then(Decimal::parse).unwrap_or(default);
            let (f, e) = (value("Factor", one).times(factor), value("Extra", Decimal(0)).times(factor).plus(extra));
            let node = result.get_or_insert_with(|| node.clone());
            node.make(&format!("{path}/Factor")).text = f.text();
            node.make(&format!("{path}/Extra")).text = e.text();
            continue;
        }
        // Values that are only written down when they differ from the usual ones.
        let usual = match (component, rest) {
            ("Loot", _) | ("Promotion", "TrickleRate") => Some("0"),
            ("Player", "MaxPopulation") => Some("1"),
            ("Trainer" | "Researcher", rest) if rest.contains("CostMultiplier/") => Some("1"),
            ("Trainer", "BatchTimeModifier") => Some("1"),
            _ => None,
        };
        let Some(old) = old.text_at(path).or(usual) else { continue };
        let new = match replacement {
            Some(text) => text.clone(),
            None => match Decimal::parse(old) {
                Some(value) => value.times(factor).plus(extra).text(),
                None => continue,
            },
        };
        result.get_or_insert_with(|| node.clone()).make(path).text = new;
    }
    result
}

/// What is left of a hunted animal: only the meat and its looks.
fn carcass(living: &Node) -> Node {
    let mut node = Node::default();
    for part in ["Footprint", "Identity", "Position", "ResourceSupply", "VisualActor", "Minimap", "Selectable"] {
        if let Some(value) = living.children.get(part) {
            node.children.insert(part.to_owned(), value.clone());
        }
    }
    for (path, text) in [("BlockMovement", "false"), ("BlockPathfinding", "false"), ("BlockFoundation", "false"), ("BlockConstruction", "true"), ("DeleteUponConstruction", "true"), ("Static/@width", "2.0"), ("Static/@depth", "2.0")] {
        node.make(&format!("Obstruction/{path}")).text = text.to_owned();
    }
    node
}

/// Something that stands under water: nobody can do anything with it, it can only be seen.
fn sunken(dry: &Node) -> Node {
    let mut node = Node::default();
    for part in ["Footprint", "Identity", "Position", "VisualActor"] {
        if let Some(value) = dry.children.get(part) {
            node.children.insert(part.to_owned(), value.clone());
        }
    }
    for list in ["Classes", "VisibleClasses"] {
        node.make(&format!("Identity/{list}")).text = String::new();
    }
    node
}

impl Kinds {
    /// Names of all templates directly in a folder.
    pub fn names(&self, folder: &str) -> Vec<String> {
        self.list(folder).into_iter().filter_map(|n| n.strip_suffix(".xml").map(|n| format!("{folder}/{n}"))).collect()
    }

    /// Everything that can be put on a map.
    pub fn all_names(&self) -> Vec<String> {
        let mut names = self.templates.names().unwrap_or_default();
        names.retain(|n| !n.rsplit('/').next().is_some_and(|n| n.starts_with("template_")) && !n.starts_with("special/player"));
        names
    }

    pub fn folders(&self, folder: &str) -> Vec<String> {
        self.list(folder).into_iter().filter(|n| !n.contains('.')).collect()
    }

    fn list(&self, folder: &str) -> Vec<String> {
        let mut names: Vec<String> = std::fs::read_dir(self.root.join(folder)).into_iter().flatten().flatten().filter_map(|e| e.file_name().into_string().ok()).collect();
        names.sort();
        names
    }

    pub fn has_class(&mut self, name: &str, class: &str) -> bool {
        self.node(name).is_some_and(|n| ["Identity/Classes", "Identity/VisibleClasses"].iter().filter_map(|p| n.get(p)).flat_map(|n| n.tokens()).any(|c| c == class))
    }

    /// `root` is the folder with `templates` and `data`.
    pub fn new(root: &Path) -> Result<Self, String> {
        let mut words = Words::default();
        let technologies = modifications::technologies(&root.join("data/technologies"))?.into_iter().map(|(name, t)| (name, Arc::new(t))).collect();
        let auras: Vec<AuraRules> = modifications::auras(&root.join("data/auras"))?.into_values().map(|aura| AuraRules { affects: Classes::groups(&aura.affects, &mut words), modifiers: modifiers(&aura.modifications, &mut words), aura }).collect();
        let aura_numbers = auras.iter().enumerate().map(|(i, a)| (a.aura.name.clone(), i as u16)).collect();
        Ok(Self { root: root.join("templates"), templates: Templates::new(root.join("templates")), nodes: HashMap::new(), kinds: HashMap::new(), changed: HashMap::new(), modifiers: Vec::new(), versions: Vec::new(), technologies, auras, aura_numbers, words })
    }

    /// Read a template from its file.
    fn load(&self, name: &str) -> Option<Node> {
        if let Some(living) = name.strip_prefix("resource|") {
            return self.load(living).map(|n| carcass(&n));
        }
        if let Some(dry) = name.strip_prefix("sunken|") {
            return self.load(dry).map(|n| sunken(&n));
        }
        if let Some(plain) = name.strip_prefix("ungarrisonable|") {
            let mut node = self.load(plain)?;
            node.children.remove("Garrisonable");
            return Some(node);
        }
        self.templates.load(name, &mut Vec::new()).ok()
    }

    /// What a building leaves behind, only for the display: its actor and the seconds until it sinks into the ground.
    pub fn leftovers(&self, name: &str) -> Option<(String, f32)> {
        let node = self.load(name.trim_start_matches("decay|"))?;
        Some((node.text_at("VisualActor/Actor")?.trim_end_matches(".xml").to_owned(), node.text_at("Decay/DelayTime").and_then(|t| t.trim().parse().ok()).unwrap_or(15.0)))
    }

    pub fn node(&mut self, name: &str) -> Option<Arc<Node>> {
        if let Some(node) = self.nodes.get(name) {
            return node.clone();
        }
        let node = self.load(name).map(Arc::new);
        self.nodes.insert(name.to_owned(), node.clone());
        node
    }

    pub fn exists(&mut self, name: &str) -> bool {
        self.node(name).is_some()
    }

    /// The kind as it is without any technology.
    /// The values of a kind for a player if somebody has asked for them before.
    pub fn ready(&self, name: &str, player: u8) -> Option<Arc<Kind>> {
        self.changed.get(&(player, name.to_owned(), Vec::new())).or_else(|| self.kinds.get(name)).cloned()
    }

    /// Maps for several peoples use stand-ins: what a people puts in their place, or nothing.
    pub fn replacement(&mut self, name: &str, civ: &str, special: &std::collections::BTreeMap<String, String>) -> Option<String> {
        let (filters, plain) = name.rfind('|').map_or(("", name), |at| name.split_at(at + 1));
        let Some(node) = self.node(plain) else { return Some(name.to_owned()) };
        let Some(replacer) = node.get("SkirmishReplacer") else { return Some(name.to_owned()) };
        let by = special.get(plain).map(String::as_str).or_else(|| replacer.text_at("general")).filter(|by| !by.is_empty() && civ != "gaia")?;
        Some(format!("{filters}{}", by.replace("{civ}", civ)))
    }

    pub fn get(&mut self, name: &str) -> Result<Arc<Kind>, String> {
        if let Some(kind) = self.kinds.get(name) {
            return Ok(kind.clone());
        }
        let node = self.node(name).ok_or_else(|| format!("there is no '{name}'"))?;
        let kind = Arc::new(Kind::read(name, &node, &mut self.words)?);
        self.kinds.insert(name.to_owned(), kind.clone());
        Ok(kind)
    }

    /// The kind as it is for a player and under the influence of these auras.
    pub fn of(&mut self, name: &str, player: u8, auras: &[u16]) -> Result<Arc<Kind>, String> {
        let base = self.get(name)?;
        if auras.is_empty() && self.modifiers.get(player as usize).is_none_or(Vec::is_empty) {
            return Ok(base);
        }
        let key = (player, name.to_owned(), auras.to_vec());
        if let Some(kind) = self.changed.get(&key) {
            return Ok(kind.clone());
        }
        let node = self.node(name).expect("the kind was read before");
        let own: Vec<&Modifier> = self.modifiers.get(player as usize).into_iter().flatten().collect();
        let from_auras: Vec<&Modifier> = auras.iter().flat_map(|a| &self.auras[*a as usize].modifiers).collect();
        let first = change(&node, &base.classes, &own);
        let second = change(first.as_ref().unwrap_or(&node), &base.classes, &from_auras);
        let kind = match second.or(first) {
            Some(node) => Arc::new(Kind::read(name, &node, &mut self.words)?),
            None => base,
        };
        self.changed.insert(key, kind.clone());
        Ok(kind)
    }

    /// Values of a player's people such as `Player/MaxPopulation`, with everything researched so far.
    pub fn player_value(&mut self, civ: &str, player: u8, auras: &[u16], path: &str) -> Option<Decimal> {
        let node = self.node(&format!("special/players/{civ}"))?;
        let mut classes: Vec<Word> = ["Identity/Classes", "Identity/VisibleClasses"].iter().filter_map(|p| node.get(p)).flat_map(|n| n.tokens()).map(|c| self.words.number(c)).collect();
        classes.sort();
        let all: Vec<&Modifier> = self.modifiers.get(player as usize).into_iter().flatten().chain(auras.iter().flat_map(|a| &self.auras[*a as usize].modifiers)).filter(|m| m.value == path).collect();
        let changed = change(&node, &classes, &all);
        changed.as_ref().unwrap_or(&node).text_at(path).and_then(Decimal::parse)
    }

    /// Set what a player has researched and which global auras work for them.
    pub fn set_modifiers<'a>(&mut self, player: u8, technologies: impl Iterator<Item = &'a String>, auras: &[u16], difficulty: Option<u8>, fast: bool, house_rules: &[(String, String, Change)]) {
        let handicaps = difficulty.into_iter().flat_map(|d| HANDICAPS.map(|(value, factors)| (value, factors[usize::from(d).min(5)]))).filter(|(_, factor)| *factor != "1");
        let general = handicaps.chain(FAST.into_iter().filter(|_| fast));
        let mut list: Vec<Modifier> = general.map(|(value, factor)| Modifier { value: value.to_owned(), affects: Classes::read("Structure Unit", &mut self.words), change: Change::Multiply(Decimal::parse(factor).unwrap()) }).collect();
        for (value, classes, change) in house_rules {
            list.push(Modifier { value: value.clone(), affects: Classes::read(classes, &mut self.words), change: change.clone() });
        }
        for technology in technologies.filter_map(|t| self.technologies.get(t)) {
            list.extend(modifiers(&technology.modifications, &mut self.words));
        }
        list.extend(auras.iter().flat_map(|a| self.auras[*a as usize].modifiers.iter().cloned()));
        if self.modifiers.len() <= player as usize {
            self.modifiers.resize(player as usize + 1, Vec::new());
            self.versions.resize(player as usize + 1, 0);
        }
        self.modifiers[player as usize] = list;
        self.versions[player as usize] += 1;
        self.changed.retain(|(p, ..), _| *p != player);
    }

    /// Read everything that a people can have, so that nobody has to wait for the files later.
    pub(crate) fn prepare(&mut self, civ: &str) {
        for name in ["structures", "units"].iter().flat_map(|folder| self.names(&format!("{folder}/{civ}"))).collect::<Vec<_>>() {
            // Some files are only parts of others and not complete by themselves.
            let _ = self.get(&name);
        }
    }

    pub fn aura(&self, name: &str) -> Option<u16> {
        self.aura_numbers.get(name).copied()
    }

    /// What the files say about an aura.
    pub fn aura_rules(&self, name: &str) -> Option<&modifications::Aura> {
        Some(&self.auras[*self.aura_numbers.get(name)? as usize].aura)
    }
}

/// Looks up kinds for somebody who must not change the world, such as a computer opponent.
#[derive(Default)]
pub struct Library {
    nodes: HashMap<String, Option<Arc<Node>>>,
    kinds: HashMap<String, Option<Arc<Kind>>>,
    /// Kinds with classes that the world had never heard of. They have to be read again when it learns new words.
    unusual: Vec<String>,
    words: Words,
    known_words: usize,
    version: u32,
}

impl Library {
    /// The kind as it is for a player at the moment, nothing if it does not exist.
    pub fn kind(&mut self, kinds: &Kinds, name: &str, player: u8) -> Option<Arc<Kind>> {
        self.refresh(kinds, player);
        if let Some(kind) = self.kinds.get(name) {
            return kind.clone();
        }
        let kind = self.read(kinds, name, player);
        self.kinds.insert(name.to_owned(), kind.clone());
        kind
    }

    /// Forget what is no longer true.
    fn refresh(&mut self, kinds: &Kinds, player: u8) {
        let version = kinds.versions.get(player as usize).copied().unwrap_or(0);
        if self.version != version {
            self.version = version;
            self.kinds.clear();
            self.unusual.clear();
        }
        if self.known_words != kinds.words.count() {
            self.known_words = kinds.words.count();
            self.words = kinds.words.clone();
            for name in self.unusual.drain(..) {
                self.kinds.remove(&name);
            }
        }
    }

    fn read(&mut self, kinds: &Kinds, name: &str, player: u8) -> Option<Arc<Kind>> {
        let modifiers = kinds.modifiers.get(player as usize).map_or(&[][..], Vec::as_slice);
        let ready = if modifiers.is_empty() { kinds.kinds.get(name) } else { kinds.changed.get(&(player, name.to_owned(), Vec::new())) };
        if let Some(kind) = ready {
            return Some(kind.clone());
        }
        let node = self.nodes.entry(name.to_owned()).or_insert_with(|| kinds.nodes.get(name).cloned().unwrap_or_else(|| kinds.load(name).map(Arc::new))).clone()?;
        let classes = match kinds.kinds.get(name) {
            Some(base) => base.classes.clone(),
            None => Kind::read(name, &node, &mut self.words).ok()?.classes,
        };
        let changed = change(&node, &classes, &modifiers.iter().collect::<Vec<_>>());
        let kind = Kind::read(name, changed.as_ref().unwrap_or(&node), &mut self.words).ok()?;
        if self.words.count() > self.known_words {
            // The world will give these numbers to other words.
            self.unusual.push(name.to_owned());
            self.words = kinds.words.clone();
        }
        Some(Arc::new(kind))
    }
}
