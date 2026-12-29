//! Technologies and auras: what they need, cost and change.
use crate::node::Node;
use serde_json::Value;
use std::collections::BTreeMap;
use std::fs;
use std::path::Path;

pub const RESOURCES: [&str; 4] = ["food", "wood", "stone", "metal"];

/// Decimal number with twelve exact digits after the point.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub struct Decimal(pub i128);

impl Decimal {
    const ONE: i128 = 1_000_000_000_000;

    pub fn parse(text: &str) -> Option<Self> {
        let text = text.trim();
        let (negative, digits) = text.strip_prefix('-').map_or((false, text.strip_prefix('+').unwrap_or(text)), |t| (true, t));
        let (whole, part) = digits.split_once('.').unwrap_or((digits, ""));
        if whole.is_empty() && part.is_empty() || !whole.bytes().chain(part.bytes()).all(|b| b.is_ascii_digit()) {
            return None;
        }
        let part: String = part.chars().chain(std::iter::repeat('0')).take(12).collect();
        let value = whole.parse::<i128>().unwrap_or(0).checked_mul(Self::ONE)? + part.parse::<i128>().ok()?;
        Some(Self(if negative { -value } else { value }))
    }

    pub fn times(self, other: Self) -> Self {
        Self(self.0 * other.0 / Self::ONE)
    }

    pub fn plus(self, other: Self) -> Self {
        Self(self.0 + other.0)
    }

    pub fn text(self) -> String {
        let (sign, value) = (if self.0 < 0 { "-" } else { "" }, self.0.unsigned_abs());
        let (whole, part) = (value / Self::ONE as u128, value % Self::ONE as u128);
        if part == 0 { format!("{sign}{whole}") } else { format!("{sign}{whole}.{part:012}").trim_end_matches('0').to_owned() }
    }

    /// 16.16 fixed-point value.
    pub fn fixed(self) -> i32 {
        ((self.0 << 16) / Self::ONE) as i32
    }
}

#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub enum Change {
    Multiply(Decimal),
    Add(Decimal),
    Replace(String),
}

#[derive(Clone, Debug)]
pub struct Modification {
    /// Path of the value, for example `Health/Max`.
    pub value: String,
    /// Groups of classes; an object is affected if it fulfils one group completely. `!` means not.
    pub affects: Vec<Vec<String>>,
    pub change: Change,
}

/// What has to be fulfilled before something can be researched, trained or built.
#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub enum Requirement {
    Civ(String),
    NotCiv(String),
    Tech(String),
    NotTech(String),
    /// Number of objects of a class.
    Count(String, u32),
    /// Number of different kinds of a class.
    Variants(String, u32),
    All(Vec<Requirement>),
    Any(Vec<Requirement>),
}

impl Requirement {
    /// `fulfilled` decides about everything except the people.
    pub fn is_met(&self, civ: &str, fulfilled: &impl Fn(&Requirement) -> bool) -> bool {
        match self {
            Self::Civ(name) => name == civ,
            Self::NotCiv(name) => name != civ,
            Self::All(list) => {
                // Several peoples in one list mean any of them.
                let mut peoples = list.iter().filter(|r| matches!(r, Self::Civ(_))).peekable();
                (peoples.peek().is_none() || peoples.any(|r| r.is_met(civ, fulfilled))) && list.iter().filter(|r| !matches!(r, Self::Civ(_))).all(|r| r.is_met(civ, fulfilled))
            }
            Self::Any(list) => list.iter().any(|r| r.is_met(civ, fulfilled)) && !list.iter().any(|r| matches!(r, Self::NotCiv(name) if name == civ)),
            other => fulfilled(other),
        }
    }

    fn from_json(value: &Value) -> Option<Self> {
        let (name, value) = value.as_object()?.iter().next()?;
        let text = || value.as_str().map(str::to_owned);
        let list = || value.as_array()?.iter().map(Self::from_json).collect::<Option<Vec<_>>>();
        Some(match name.as_str() {
            "civ" => Self::Civ(text()?),
            "notciv" => Self::NotCiv(text()?),
            "tech" => Self::Tech(text()?),
            "all" => Self::All(list()?),
            "any" => Self::Any(list()?),
            "entity" => {
                let class = value["class"].as_str()?.to_owned();
                match value["number"].as_u64() {
                    Some(number) => Self::Count(class, number as u32),
                    None => Self::Variants(class, value["numberOfTypes"].as_u64()? as u32),
                }
            }
            _ => return None,
        })
    }

    /// Read `Requirements` of a unit or building.
    pub fn from_node(node: &Node) -> Self {
        Self::All(Self::parts(node))
    }

    fn parts(node: &Node) -> Vec<Self> {
        let mut parts = Vec::new();
        for (name, child) in &node.children {
            match name.as_str() {
                "All" => parts.push(Self::All(Self::parts(child))),
                "Any" => parts.push(Self::Any(Self::parts(child))),
                "Techs" => parts.extend(child.tokens().map(|t| t.strip_prefix('!').map_or_else(|| Self::Tech(t.to_owned()), |t| Self::NotTech(t.to_owned())))),
                "Entities" => {
                    for (class, wanted) in child.children.iter().filter(|(c, _)| !c.starts_with('@')) {
                        let number = |name: &str| wanted.text_at(name).and_then(|t| t.parse().ok());
                        parts.extend(number("Count").map(|n| Self::Count(class.clone(), n)));
                        parts.extend(number("Variants").map(|n| Self::Variants(class.clone(), n)));
                    }
                }
                _ => {}
            }
        }
        parts
    }
}

#[derive(Clone, Debug)]
pub struct Technology {
    pub name: String,
    pub generic_name: String,
    /// Own names of the peoples.
    pub specific_names: BTreeMap<String, String>,
    pub description: String,
    pub tooltip: String,
    pub icon: String,
    pub cost: [i32; 4],
    pub seconds: i32,
    pub requirement: Requirement,
    pub requirement_text: String,
    pub supersedes: Option<String>,
    pub replaces: Vec<String>,
    pub automatic: bool,
    /// Two technologies of which only one can be chosen.
    pub choice: Option<(String, String)>,
    pub pair: Option<String>,
    pub modifications: Vec<Modification>,
    pub sound: String,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Reach {
    Range,
    Global,
    Player,
    Garrison,
    GarrisonedUnits,
    TurretedUnits,
    Formation,
    /// Only a description.
    Nothing,
}

#[derive(Clone, Debug)]
pub struct Aura {
    pub name: String,
    pub reach: Reach,
    pub radius: i32,
    pub affects: Vec<Vec<String>>,
    /// Player, Ally, MutualAlly, ExclusiveMutualAlly, Enemy or Neutral.
    pub players: Vec<String>,
    pub modifications: Vec<Modification>,
    pub title: String,
    pub description: String,
    pub icon: String,
    pub stackable: bool,
    pub technology: Option<String>,
}

fn text(value: &Value, name: &str) -> String {
    value[name].as_str().unwrap_or("").to_owned()
}

fn groups(value: &Value) -> Vec<Vec<String>> {
    let split = |v: &Value| v.as_str().unwrap_or("").split([' ', '+']).filter(|s| !s.is_empty()).map(str::to_owned).collect();
    value.as_array().filter(|a| !a.is_empty()).map_or(vec![Vec::new()], |list| list.iter().map(split).collect())
}

fn modifications(json: &Value, affects: &[Vec<String>]) -> Result<Vec<Modification>, String> {
    json["modifications"].as_array().into_iter().flatten().map(|m| {
        let own = m["affects"].as_str().unwrap_or("").split_ascii_whitespace().map(str::to_owned);
        let affects = affects.iter().map(|group| group.iter().cloned().chain(own.clone()).collect()).collect();
        let number = |v: &Value| v.as_number().and_then(|n| Decimal::parse(&n.to_string()));
        let change = if let Some(factor) = number(&m["multiply"]) {
            Change::Multiply(factor)
        } else if let Some(more) = number(&m["add"]) {
            Change::Add(more)
        } else {
            match &m["replace"] {
                Value::Null => return Err(format!("nothing to do for '{}'", m["value"])),
                Value::String(text) => Change::Replace(text.clone()),
                other => Change::Replace(other.to_string()),
            }
        };
        Ok(Modification { value: text(m, "value"), affects, change })
    }).collect()
}

fn technology(name: &str, json: &Value) -> Result<Technology, String> {
    let affects = groups(&json["affects"]);
    let number = |v: &Value| v.as_i64().unwrap_or(0) as i32;
    let mut requirement = match &json["requirements"] {
        Value::Null => Requirement::All(Vec::new()),
        value => Requirement::from_json(value).ok_or("requirements cannot be understood")?,
    };
    let supersedes = json["supersedes"].as_str().map(str::to_owned);
    if let Some(older) = &supersedes {
        requirement = Requirement::All(vec![Requirement::All(vec![requirement]), Requirement::Tech(older.clone())]);
    }
    let names = |v: &Value| v.as_object().into_iter().flatten().filter_map(|(k, v)| Some((k.clone(), v.as_str()?.to_owned()))).collect();
    Ok(Technology {
        name: name.to_owned(),
        generic_name: text(json, "genericName"),
        specific_names: names(&json["specificName"]),
        description: text(json, "description"),
        tooltip: text(json, "tooltip"),
        icon: text(json, "icon"),
        cost: RESOURCES.map(|r| number(&json["cost"][r])),
        seconds: number(&json["researchTime"]),
        requirement,
        requirement_text: text(json, "requirementsTooltip"),
        supersedes,
        replaces: json["replaces"].as_array().into_iter().flatten().filter_map(|v| v.as_str().map(str::to_owned)).collect(),
        automatic: json["autoResearch"].as_bool().unwrap_or(false),
        choice: json["top"].as_str().zip(json["bottom"].as_str()).map(|(a, b)| (a.to_owned(), b.to_owned())),
        pair: json["pair"].as_str().map(str::to_owned),
        modifications: modifications(json, &affects)?,
        sound: text(json, "soundComplete"),
    })
}

fn aura(name: &str, json: &Value) -> Result<Aura, String> {
    let affects = groups(&json["affects"]);
    let reach = match json["type"].as_str() {
        Some("range") => Reach::Range,
        Some("global") => Reach::Global,
        Some("player") => Reach::Player,
        Some("garrison") => Reach::Garrison,
        Some("garrisonedUnits") => Reach::GarrisonedUnits,
        Some("turretedUnits") => Reach::TurretedUnits,
        Some("formation") => Reach::Formation,
        None => Reach::Nothing,
        Some(other) => return Err(format!("unknown type '{other}'")),
    };
    let players: Vec<String> = json["affectedPlayers"].as_array().into_iter().flatten().filter_map(|v| v.as_str().map(str::to_owned)).collect();
    Ok(Aura {
        name: name.to_owned(),
        reach,
        radius: json["radius"].as_i64().unwrap_or(0) as i32,
        modifications: modifications(json, &affects)?,
        affects,
        players: if players.is_empty() { vec!["Player".to_owned()] } else { players },
        title: text(json, "auraName"),
        description: text(json, "auraDescription"),
        icon: text(json, "overlayIcon"),
        stackable: json["stackable"].as_bool().unwrap_or(false),
        technology: json["requiredTechnology"].as_str().map(str::to_owned),
    })
}

fn read_all<T>(root: &Path, read: impl Fn(&str, &Value) -> Result<T, String>) -> Result<BTreeMap<String, T>, String> {
    let (mut found, mut open) = (BTreeMap::new(), vec![root.to_owned()]);
    while let Some(folder) = open.pop() {
        for entry in fs::read_dir(&folder).map_err(|e| format!("{}: {e}", folder.display()))?.flatten() {
            let path = entry.path();
            if path.is_dir() {
                open.push(path);
            } else if path.extension().is_some_and(|e| e == "json") {
                let name = path.strip_prefix(root).unwrap().with_extension("").to_string_lossy().replace('\\', "/");
                let content = fs::read_to_string(&path).map_err(|e| format!("{name}: {e}"))?;
                let json: Value = serde_json::from_str(content.trim_start_matches('\u{feff}')).map_err(|e| format!("{name}: {e}"))?;
                found.insert(name.clone(), read(&name, &json).map_err(|e| format!("{name}: {e}"))?);
            }
        }
    }
    Ok(found)
}

/// All technologies of a folder by name.
pub fn technologies(root: &Path) -> Result<BTreeMap<String, Technology>, String> {
    read_all(root, technology)
}

/// All auras of a folder by name.
pub fn auras(root: &Path) -> Result<BTreeMap<String, Aura>, String> {
    read_all(root, aura)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn data() -> std::path::PathBuf {
        Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data/simulation/data")
    }

    #[test]
    fn decimals_are_exact() {
        let calculate = |a: &str, b: &str| Decimal::parse(a).unwrap().times(Decimal::parse(b).unwrap()).text();
        assert_eq!(calculate("100", "1.15"), "115");
        assert_eq!(calculate("-2.5", "0.8"), "-2");
        assert_eq!(calculate("0.75", "1.25"), "0.9375");
        assert_eq!(Decimal::parse("1.5").unwrap().fixed(), 98304);
        assert!(Decimal::parse("Infinity").is_none());
    }

    #[test]
    fn everything_can_be_read() {
        let technologies = technologies(&data().join("technologies")).unwrap();
        let auras = auras(&data().join("auras")).unwrap();
        assert_eq!((technologies.len(), auras.len()), (177, 151));
        let swords = &technologies["soldier_attack_melee_01"];
        assert_eq!((swords.cost, swords.seconds), ([200, 0, 0, 100], 20));
        assert_eq!(swords.modifications[0].affects, [["Soldier", "!Elephant"]]);
        assert_eq!(swords.modifications[0].change, Change::Multiply(Decimal::parse("1.15").unwrap()));
        for technology in technologies.values() {
            for other in technology.supersedes.iter().chain(&technology.pair).chain(technology.choice.iter().flat_map(|(a, b)| [a, b])) {
                assert!(technologies.contains_key(other), "{} needs {other}", technology.name);
            }
        }
    }

    #[test]
    fn requirements_of_the_town_phase() {
        let technologies = technologies(&data().join("technologies")).unwrap();
        let town = &technologies["phase_town_generic"].requirement;
        let met = |villages: u32, village_phase: bool| {
            town.is_met("rome", &|r| match r {
                Requirement::Count(class, number) => class == "Village" && villages >= *number,
                Requirement::Tech(name) => name == "phase_village" && village_phase,
                _ => false,
            })
        };
        assert!(met(5, true) && !met(4, true) && !met(5, false));
    }
}
