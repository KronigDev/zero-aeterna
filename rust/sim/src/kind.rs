//! Kinds of objects with all their values in ready-to-use form.
//!
//! Researched technologies and auras never cost time when a value is read: whoever is affected gets
//! an own, completely calculated `Kind`.
use crate::arms::Arms;
use crate::fixed::{Fixed, Vec2};
use data::modifications::{Decimal, Requirement};
use data::node::Node;
use std::collections::{BTreeMap, HashMap};

pub const RESOURCES: [&str; 4] = ["food", "wood", "stone", "metal"];
/// Amount of food, wood, stone and metal.
pub type Amounts = [Fixed; 4];

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash, serde::Serialize, serde::Deserialize)]
pub struct Word(pub u16);

/// Gives every word a small number, so that classes can be compared quickly.
#[derive(Clone, Debug, Default, serde::Serialize, serde::Deserialize)]
#[serde(from = "Vec<String>", into = "Vec<String>")]
pub struct Words {
    numbers: HashMap<String, Word>,
    texts: Vec<String>,
}

impl From<Vec<String>> for Words {
    fn from(texts: Vec<String>) -> Self {
        Self { numbers: texts.iter().enumerate().map(|(i, t)| (t.clone(), Word(i as u16))).collect(), texts }
    }
}

impl From<Words> for Vec<String> {
    fn from(words: Words) -> Self {
        words.texts
    }
}

impl Words {
    pub fn number(&mut self, text: &str) -> Word {
        if let Some(&word) = self.numbers.get(text) {
            return word;
        }
        let word = Word(u16::try_from(self.texts.len()).expect("fewer than 65536 words"));
        self.texts.push(text.to_owned());
        self.numbers.insert(text.to_owned(), word);
        word
    }

    /// Number of a word that was used before.
    pub fn find(&self, text: &str) -> Option<Word> {
        self.numbers.get(text).copied()
    }

    /// How many words are known; grows but never shrinks.
    pub fn count(&self) -> usize {
        self.texts.len()
    }

    pub fn text(&self, word: Word) -> &str {
        &self.texts[word.0 as usize]
    }
}

/// A condition on classes: `A+B C !D` means (A and B) or C or not D.
#[derive(Clone, Debug, Default, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct Classes(Vec<Vec<(Word, bool)>>);

impl Classes {
    /// One group of classes has to be fulfilled completely; an empty group is always fulfilled.
    pub fn groups(groups: &[Vec<String>], words: &mut Words) -> Self {
        Self(groups.iter().map(|group| group.iter().map(|part| Self::term(part, words)).collect()).collect())
    }

    pub fn read(text: &str, words: &mut Words) -> Self {
        Self(text.split_ascii_whitespace().map(|all| all.split('+').map(|part| Self::term(part, words)).collect()).collect())
    }

    fn term(part: &str, words: &mut Words) -> (Word, bool) {
        match part.strip_prefix('!') {
            Some(name) => (words.number(name), false),
            None => (words.number(part), true),
        }
    }

    pub fn is_empty(&self) -> bool {
        self.0.is_empty()
    }

    /// For people: `A+B, C, not D`.
    pub fn text(&self, words: &Words) -> String {
        self.0.iter().map(|all| all.iter().map(|(word, wanted)| format!("{}{}", if *wanted { "" } else { "!" }, words.text(*word))).collect::<Vec<_>>().join("+")).collect::<Vec<_>>().join(" ")
    }

    /// `classes` must be sorted.
    pub fn matches(&self, classes: &[Word]) -> bool {
        self.0.iter().any(|all| all.iter().all(|(word, wanted)| classes.binary_search(word).is_ok() == *wanted))
    }
}

#[derive(Clone, Copy, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub enum Shape {
    Circle(Fixed),
    /// Width along x and depth along z.
    Square(Fixed, Fixed),
}

#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub enum Solid {
    Unit,
    /// Rectangles relative to the middle of the object: offset, width and depth.
    Static(Vec<(Vec2, Fixed, Fixed)>),
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Obstruction {
    pub solid: Solid,
    pub blocks_movement: bool,
    pub blocks_pathfinding: bool,
    pub blocks_foundation: bool,
    pub blocks_construction: bool,
    pub removed_by_construction: bool,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash, serde::Serialize, serde::Deserialize)]
pub enum Passability {
    #[default]
    Default,
    Large,
    Ship,
    ShipSmall,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Motion {
    pub walk_speed: Fixed,
    pub run_multiplier: Fixed,
    pub acceleration: Fixed,
    pub instant_turn_angle: Fixed,
    pub turn_rate: Fixed,
    pub weight: Fixed,
    pub passability: Passability,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Health {
    pub max: Fixed,
    pub regeneration: Fixed,
    pub idle_regeneration: Fixed,
    pub unhealable: bool,
    pub remains: Option<String>,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Cost {
    pub resources: Amounts,
    pub population: i32,
    pub seconds: Fixed,
}

/// A resource with its sub-type, for example food and grain.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, serde::Serialize, serde::Deserialize)]
pub struct Good {
    pub resource: u8,
    pub detail: Word,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Gatherer {
    pub range: Fixed,
    /// Units per second, already multiplied by the base speed.
    pub rates: Vec<(Good, Fixed)>,
    pub capacities: Amounts,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Change {
    pub value: Fixed,
    pub interval: u32,
    pub delay: u32,
    pub state: Vec<String>,
    pub lower: Option<Fixed>,
    pub upper: Option<Fixed>,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Supply {
    pub good: Good,
    pub max: Option<Fixed>,
    pub max_gatherers: usize,
    pub diminishing_returns: Option<Fixed>,
    pub kill_first: bool,
    pub changes: Vec<Change>,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Dropsite {
    pub accepts: [bool; 4],
    pub sharable: bool,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Placement {
    pub category: String,
    pub on_shore: bool,
    /// Wherever people can walk, also through shallow water. That lets walls close off a coast.
    pub in_shallows: bool,
    pub own: bool,
    pub ally: bool,
    pub neutral: bool,
    pub enemy: bool,
    /// Class to keep away from with the smallest and largest allowed distance.
    pub distance: Option<(Classes, Fixed, Option<Fixed>)>,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Garrison {
    pub max: Fixed,
    pub accepts: Classes,
    pub ejects_on_destroy: Classes,
    pub eject_health: Fixed,
    pub heal: Fixed,
    pub loading_range: Fixed,
    pub pickup: bool,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Territory {
    pub root: bool,
    pub weight: u32,
    pub radius: Fixed,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Capture {
    pub points: Fixed,
    pub regeneration: Fixed,
    pub garrison_regeneration: Fixed,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Trainer {
    /// Time for many at once is their number to the power of this.
    pub batch_exponent: Fixed,
    pub kinds: Vec<String>,
    /// Factors on food, wood, stone, metal and time.
    pub price: Amounts,
    pub time: Fixed,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Researcher {
    pub technologies: Vec<String>,
    pub price: Amounts,
    pub time: Fixed,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub enum Figure {
    Square,
    Triangle,
    Scattered,
}

/// Which places of a formation are filled first.
#[derive(Clone, Copy, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub enum Filling {
    Rows,
    FromTheSides,
    ToTheCenter,
}

/// A way of moving for certain places; negative numbers count from the end.
#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct Posture {
    pub rows: (i32, i32),
    pub columns: (i32, i32),
    pub name: String,
}

/// How a formation is built up.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Array {
    pub required: usize,
    pub problem: String,
    pub speed: Fixed,
    pub figure: Figure,
    /// Larger turns change who stands where.
    pub max_turn: Fixed,
    pub sorting: Vec<Word>,
    pub column_sorting: Vec<Word>,
    pub filling: Filling,
    pub shifts: bool,
    /// Factors on the size of the units, across and along.
    pub separation: Vec2,
    pub ratio: Fixed,
    pub sloppiness: Fixed,
    pub min_columns: usize,
    pub max_columns: usize,
    pub max_rows: usize,
    pub gap: Fixed,
    pub postures: Vec<Posture>,
}

/// How an object follows the slope it stands on.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub enum Lean {
    #[default]
    Upright,
    /// Only forward and back.
    Pitch,
    PitchAndRoll,
}

/// What an object looks and sounds like. Means nothing to the rules.
#[derive(Clone, Debug, Default, serde::Serialize, serde::Deserialize)]
pub struct Look {
    /// Name of the model without the ending.
    pub actor: String,
    pub site_actor: String,
    pub floats: bool,
    pub float_depth: Fixed,
    pub altitude: Fixed,
    pub lean: Lean,
    /// Width of the health bar and its height above the ground.
    pub bar_width: Fixed,
    pub bar_height: Fixed,
    pub minimap: String,
    /// Sign on the minimap such as `wonder`, empty for most.
    pub minimap_sign: String,
    pub is_corpse: bool,
    /// Trigger points and invisible barriers can only be seen in the map editor.
    pub only_in_editor: bool,
    /// Occasion and sound.
    pub sounds: BTreeMap<String, String>,
    pub rally_marker: String,
    /// Whether people or ships go to its rally points.
    pub rally_way: Passability,
}

impl Look {
    fn read(r: &Reader) -> Self {
        let actor = |path: &str| r.text(path).trim_end_matches(".xml").to_owned();
        Self {
            actor: actor("VisualActor/Actor"),
            site_actor: actor("VisualActor/FoundationActor"),
            floats: r.flag("Position/Floating"),
            float_depth: r.optional("Position/FloatDepth").unwrap_or(Fixed::ZERO),
            altitude: r.optional("Position/Altitude").unwrap_or(Fixed::ZERO),
            lean: match r.text("Position/Anchor") {
                "pitch" => Lean::Pitch,
                "pitch-roll" | "roll" => Lean::PitchAndRoll,
                _ => Lean::Upright,
            },
            bar_width: r.optional("StatusBars/BarWidth").unwrap_or(Fixed::int(2)),
            bar_height: r.optional("StatusBars/HeightOffset").unwrap_or(Fixed::int(5)),
            minimap: r.text("Minimap/Type").to_owned(),
            minimap_sign: r.text("Minimap/Icon").trim_end_matches(".png").to_owned(),
            is_corpse: r.flag("Visibility/Corpse"),
            only_in_editor: r.flag("VisualActor/VisibleInAtlasOnly"),
            sounds: r.node.get("Sound/SoundGroups").into_iter().flat_map(|n| n.children.iter()).filter(|(k, _)| !k.starts_with('@')).map(|(k, n)| (k.clone(), n.text.trim().trim_end_matches(".xml").to_owned())).collect(),
            rally_marker: r.text("RallyPointRenderer/MarkerTemplate").to_owned(),
            rally_way: if r.text("RallyPointRenderer/LinePassabilityClass") == "ship" { Passability::Ship } else { Passability::Default },
        }
    }
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Kind {
    pub name: String,
    pub civ: String,
    pub generic_name: String,
    pub specific_name: String,
    pub icon: String,
    /// Units with the same name here are shown together, whatever their rank.
    pub group: String,
    /// Sorted.
    pub classes: Vec<Word>,
    /// Those that players get to see.
    pub visible_classes: Vec<String>,
    pub requirement: Requirement,
    pub phenotypes: Vec<String>,
    pub tooltip: String,
    /// Formations this unit can take.
    pub formations: Vec<String>,
    pub formation: Option<Array>,
    /// Whether the owner can give orders.
    pub controllable: bool,
    pub undeletable: bool,
    pub footprint: Option<Shape>,
    pub height: Fixed,
    pub obstruction: Option<Obstruction>,
    pub motion: Option<Motion>,
    pub health: Option<Health>,
    pub cost: Option<Cost>,
    pub population_bonus: i32,
    pub gatherer: Option<Gatherer>,
    pub supply: Option<Supply>,
    pub dropsite: Option<Dropsite>,
    pub builder: Option<(Fixed, Vec<String>)>,
    pub trainer: Option<Trainer>,
    pub researcher: Option<Researcher>,
    pub placement: Option<Placement>,
    pub garrison: Option<Garrison>,
    pub garrison_size: Option<Fixed>,
    /// May stand on walls and towers.
    pub turretable: bool,
    pub territory: Option<Territory>,
    pub capture: Option<Capture>,
    pub vision: Fixed,
    pub loot: Amounts,
    pub experience: Fixed,
    /// Factor on the building time when the object is repaired; missing if it cannot be repaired.
    pub repair_ratio: Option<Fixed>,
    /// Kind of limit that applies when units are trained, for example for heroes.
    pub training_category: Option<String>,
    /// What stands in for this placeholder on skirmish maps; `{civ}` is the people of the owner.
    pub replacement: Option<String>,
    pub is_placeholder: bool,
    /// Most of this kind in one match.
    pub match_limit: Option<i32>,
    pub arms: Arms,
    pub look: Look,
}

/// Reads values and remembers the first thing that is missing or wrong.
pub(crate) struct Reader<'a> {
    pub node: &'a Node,
    problem: Option<String>,
}

impl<'a> Reader<'a> {
    pub fn complain(&mut self, problem: String) {
        self.problem.get_or_insert(problem);
    }

    pub fn has(&self, path: &str) -> bool {
        self.node.get(path).is_some()
    }

    pub fn optional(&self, path: &str) -> Option<Fixed> {
        self.node.get(path).map(|n| Fixed(n.number()))
    }

    pub fn number(&mut self, path: &str) -> Fixed {
        self.optional(path).unwrap_or_else(|| {
            self.problem.get_or_insert_with(|| format!("{path} is missing"));
            Fixed::ZERO
        })
    }

    pub fn or_zero(&self, path: &str) -> Fixed {
        self.optional(path).unwrap_or(Fixed::ZERO)
    }

    pub fn text(&self, path: &str) -> &'a str {
        self.node.text_at(path).unwrap_or("")
    }

    pub fn flag(&self, path: &str) -> bool {
        self.text(path) == "true"
    }

    pub fn list(&self, path: &str) -> Vec<String> {
        self.node.get(path).map(|n| n.tokens().map(str::to_owned).collect()).unwrap_or_default()
    }

    pub fn amounts(&self, path: &str) -> Amounts {
        RESOURCES.map(|r| self.or_zero(&format!("{path}/{r}")))
    }

    /// Factors, 1 if nothing is said.
    fn factors(&self, path: &str) -> Amounts {
        RESOURCES.map(|r| self.optional(&format!("{path}/{r}")).unwrap_or(Fixed::ONE))
    }

    /// A whole number, zero if nothing is said. It can be too large for `Fixed`.
    pub fn whole(&self, path: &str) -> u32 {
        self.node.text_at(path).and_then(Decimal::parse).map_or(0, |d| u32::try_from(d.0 / 1_000_000_000_000).unwrap_or(0))
    }

    /// Whole milliseconds, zero if nothing is said.
    pub fn milliseconds(&self, path: &str) -> u32 {
        self.whole(path)
    }

    fn good(&mut self, text: &str, words: &mut Words) -> Good {
        let (resource, detail) = text.split_once('.').unwrap_or((text, ""));
        let resource = RESOURCES.iter().position(|r| *r == resource).unwrap_or_else(|| {
            self.problem.get_or_insert_with(|| format!("unknown resource '{text}'"));
            0
        });
        Good { resource: resource as u8, detail: words.number(detail) }
    }
}

impl Kind {
    fn formation(r: &mut Reader, words: &mut Words) -> Array {
        let count = |r: &Reader, name: &str| r.or_zero(&format!("Formation/{name}")).floor().max(0) as usize;
        let range = |text: &str| {
            let (from, to) = text.trim().split_once("..")?;
            Some((from.trim().parse().ok()?, to.trim().parse().ok()?))
        };
        let postures = r.text("Formation/AnimationVariants").split([';']).filter_map(|entry| {
            let (places, name) = entry.split_once(':')?;
            let (rows, columns) = places.split_once(',')?;
            // The original has a typo here: a colon instead of a semicolon after the name.
            Some(Posture { rows: range(rows)?, columns: range(columns)?, name: name.split(':').next()?.trim().to_owned() })
        }).collect();
        Array {
            required: count(r, "RequiredMemberCount"),
            problem: r.text("Formation/DisabledTooltip").to_owned(),
            speed: r.number("Formation/SpeedMultiplier"),
            figure: match r.text("Formation/FormationShape") {
                "triangle" => Figure::Triangle,
                "special" => Figure::Scattered,
                _ => Figure::Square,
            },
            max_turn: r.number("Formation/MaxTurningAngle"),
            sorting: r.list("Formation/SortingClasses").iter().map(|c| words.number(c)).collect(),
            column_sorting: ["Cavalry", "Infantry"].iter().map(|c| words.number(c)).collect(),
            filling: match r.text("Formation/SortingOrder") {
                "fillFromTheSides" => Filling::FromTheSides,
                "fillToTheCenter" => Filling::ToTheCenter,
                _ => Filling::Rows,
            },
            shifts: r.flag("Formation/ShiftRows"),
            separation: Vec2::new(r.number("Formation/UnitSeparationWidthMultiplier"), r.number("Formation/UnitSeparationDepthMultiplier")),
            ratio: r.number("Formation/WidthDepthRatio"),
            sloppiness: r.number("Formation/Sloppiness"),
            min_columns: count(r, "MinColumns"),
            max_columns: count(r, "MaxColumns"),
            max_rows: count(r, "MaxRows"),
            gap: r.or_zero("Formation/CenterGap"),
            postures,
        }
    }

    pub fn read(name: &str, node: &Node, words: &mut Words) -> Result<Self, String> {
        let r = &mut Reader { node, problem: None };
        let mut classes: Vec<Word> = ["Identity/Classes", "Identity/VisibleClasses", "Identity/Rank"].iter().flat_map(|p| r.list(p)).map(|c| words.number(&c)).collect();
        classes.sort();
        classes.dedup();

        let footprint = if r.has("Footprint/Circle") {
            Some(Shape::Circle(r.number("Footprint/Circle/@radius")))
        } else if r.has("Footprint/Square") {
            Some(Shape::Square(r.number("Footprint/Square/@width"), r.number("Footprint/Square/@depth")))
        } else {
            None
        };
        let kind = Self {
            name: name.to_owned(),
            civ: r.text("Identity/Civ").to_owned(),
            generic_name: r.text("Identity/GenericName").to_owned(),
            specific_name: r.text("Identity/SpecificName").to_owned(),
            icon: r.text("Identity/Icon").to_owned(),
            group: Some(r.text("Identity/SelectionGroupName")).filter(|g| !g.is_empty()).unwrap_or(name).to_owned(),
            classes,
            requirement: r.node.get("Identity/Requirements").map_or(Requirement::All(Vec::new()), Requirement::from_node),
            phenotypes: r.list("Identity/Phenotype"),
            tooltip: r.text("Identity/Tooltip").to_owned(),
            visible_classes: r.list("Identity/VisibleClasses"),
            formations: r.list("UnitAI/Formations"),
            formation: r.has("Formation").then(|| Self::formation(r, words)),
            controllable: r.node.text_at("Identity/Controllable") != Some("false"),
            undeletable: r.flag("Identity/Undeletable"),
            footprint,
            height: r.or_zero("Footprint/Height"),
            obstruction: r.has("Obstruction").then(|| Self::obstruction(r)),
            motion: r.has("UnitMotion").then(|| Self::motion(r)),
            health: r.has("Health").then(|| Health {
                max: r.number("Health/Max"),
                regeneration: r.or_zero("Health/RegenRate"),
                idle_regeneration: r.or_zero("Health/IdleRegenRate"),
                unhealable: r.flag("Health/Unhealable"),
                remains: Some(r.text("Health/SpawnEntityOnDeath")).filter(|t| !t.is_empty()).map(str::to_owned),
            }),
            cost: r.has("Cost").then(|| Cost { resources: r.amounts("Cost/Resources"), population: r.or_zero("Cost/Population").floor(), seconds: r.number("Cost/BuildTime") }),
            population_bonus: r.or_zero("Population/Bonus").floor(),
            gatherer: r.has("ResourceGatherer").then(|| Self::gatherer(r, words)),
            supply: r.has("ResourceSupply").then(|| Self::supply(r, words)),
            dropsite: r.has("ResourceDropsite").then(|| {
                let types = r.list("ResourceDropsite/Types");
                Dropsite { accepts: RESOURCES.map(|name| types.iter().any(|t| t == name)), sharable: r.flag("ResourceDropsite/Sharable") }
            }),
            builder: r.has("Builder").then(|| (r.number("Builder/Rate"), r.list("Builder/Entities"))),
            trainer: r.has("Trainer").then(|| Trainer { batch_exponent: r.optional("Trainer/BatchTimeModifier").unwrap_or(Fixed::ONE), kinds: r.list("Trainer/Entities"), price: r.factors("Trainer/TrainCostMultiplier"), time: r.optional("Trainer/TrainCostMultiplier/time").unwrap_or(Fixed::ONE) }),
            researcher: r.has("Researcher").then(|| Researcher { technologies: r.list("Researcher/Technologies"), price: r.factors("Researcher/TechCostMultiplier"), time: r.optional("Researcher/TechCostMultiplier/time").unwrap_or(Fixed::ONE) }),
            placement: r.has("BuildRestrictions").then(|| Self::placement(r, words)),
            garrison: r.has("GarrisonHolder").then(|| Garrison {
                max: r.number("GarrisonHolder/Max"),
                accepts: Classes::read(r.text("GarrisonHolder/List"), words),
                ejects_on_destroy: Classes::read(r.text("GarrisonHolder/EjectClassesOnDestroy"), words),
                eject_health: r.or_zero("GarrisonHolder/EjectHealth"),
                heal: r.or_zero("GarrisonHolder/BuffHeal"),
                loading_range: r.number("GarrisonHolder/LoadingRange"),
                pickup: r.flag("GarrisonHolder/Pickup"),
            }),
            garrison_size: r.optional("Garrisonable/Size"),
            turretable: r.node.get("Turretable").is_some(),
            territory: r.has("TerritoryInfluence").then(|| Territory { root: r.flag("TerritoryInfluence/Root"), weight: r.whole("TerritoryInfluence/Weight"), radius: r.number("TerritoryInfluence/Radius") }),
            capture: r.has("Capturable").then(|| Capture { points: r.number("Capturable/CapturePoints"), regeneration: r.number("Capturable/RegenRate"), garrison_regeneration: r.number("Capturable/GarrisonRegenRate") }),
            vision: r.or_zero("Vision/Range"),
            loot: r.amounts("Loot"),
            experience: r.or_zero("Loot/xp"),
            repair_ratio: r.optional("Repairable/RepairTimeRatio"),
            training_category: r.node.text_at("TrainingRestrictions/Category").map(str::to_owned),
            replacement: r.node.text_at("SkirmishReplacer/general").map(str::to_owned),
            is_placeholder: name.starts_with("skirmish/"),
            match_limit: r.optional("TrainingRestrictions/MatchLimit").map(Fixed::floor),
            arms: Arms::read(r, words),
            look: Look::read(r),
        };
        match r.problem.take() {
            Some(problem) => Err(format!("{name}: {problem}")),
            None => Ok(kind),
        }
    }

    fn obstruction(r: &mut Reader) -> Obstruction {
        let solid = if r.has("Obstruction/Static") {
            Solid::Static(vec![(Vec2::ZERO, r.number("Obstruction/Static/@width"), r.number("Obstruction/Static/@depth"))])
        } else if let Some(parts) = r.node.get("Obstruction/Obstructions") {
            let value = |n: &Node, name: &str| n.get(name).map_or(Fixed::ZERO, |v| Fixed(v.number()));
            Solid::Static(parts.children.iter().filter(|(name, _)| !name.starts_with('@')).map(|(_, n)| (Vec2::new(value(n, "@x"), value(n, "@z")), value(n, "@width"), value(n, "@depth"))).collect())
        } else {
            if !r.has("Obstruction/Unit") {
                r.problem.get_or_insert_with(|| "Obstruction has no shape".to_owned());
            }
            Solid::Unit
        };
        Obstruction {
            solid,
            blocks_movement: r.flag("Obstruction/BlockMovement"),
            blocks_pathfinding: r.flag("Obstruction/BlockPathfinding"),
            blocks_foundation: r.flag("Obstruction/BlockFoundation"),
            blocks_construction: r.flag("Obstruction/BlockConstruction"),
            removed_by_construction: r.flag("Obstruction/DeleteUponConstruction"),
        }
    }

    fn motion(r: &mut Reader) -> Motion {
        let passability = match r.text("UnitMotion/PassabilityClass") {
            "large" => Passability::Large,
            "ship" => Passability::Ship,
            "ship-small" => Passability::ShipSmall,
            "default" => Passability::Default,
            other => {
                r.problem.get_or_insert_with(|| format!("unknown passability '{other}'"));
                Passability::Default
            }
        };
        Motion {
            walk_speed: r.number("UnitMotion/WalkSpeed"),
            run_multiplier: r.optional("UnitMotion/RunMultiplier").unwrap_or(Fixed::ONE),
            acceleration: r.number("UnitMotion/Acceleration"),
            instant_turn_angle: r.number("UnitMotion/InstantTurnAngle"),
            turn_rate: r.number("Position/TurnRate"),
            weight: r.number("UnitMotion/Weight"),
            passability,
        }
    }

    fn gatherer(r: &mut Reader, words: &mut Words) -> Gatherer {
        let speed = r.number("ResourceGatherer/BaseSpeed");
        let names: Vec<(String, Fixed)> = r.node.get("ResourceGatherer/Rates").map(|n| n.children.iter().filter(|(name, _)| !name.starts_with('@')).map(|(name, v)| (name.clone(), Fixed(v.number()))).collect()).unwrap_or_default();
        Gatherer {
            range: r.number("ResourceGatherer/MaxDistance"),
            rates: names.into_iter().map(|(name, rate)| (r.good(&name, words), rate * speed)).collect(),
            capacities: r.amounts("ResourceGatherer/Capacities"),
        }
    }

    fn supply(r: &mut Reader, words: &mut Words) -> Supply {
        let changes: Vec<String> = r.node.get("ResourceSupply/Change").map(|n| n.children.keys().filter(|k| !k.starts_with('@')).cloned().collect()).unwrap_or_default();
        let good = r.text("ResourceSupply/Type");
        Supply {
            good: r.good(good, words),
            max: Some(r.text("ResourceSupply/Max")).filter(|t| *t != "Infinity").map(|_| r.number("ResourceSupply/Max")),
            max_gatherers: r.number("ResourceSupply/MaxGatherers").floor().max(0) as usize,
            diminishing_returns: r.optional("ResourceSupply/DiminishingReturns"),
            kill_first: r.flag("ResourceSupply/KillBeforeGather"),
            changes: changes
                .iter()
                .map(|name| {
                    let at = |field: &str| format!("ResourceSupply/Change/{name}/{field}");
                    Change {
                        value: r.number(&at("Value")),
                        interval: if r.has(&at("Interval")) { r.milliseconds(&at("Interval")) } else { 1000 },
                        delay: r.milliseconds(&at("Delay")),
                        state: r.list(&at("State")),
                        lower: r.optional(&at("LowerLimit")),
                        upper: r.optional(&at("UpperLimit")),
                    }
                })
                .collect(),
        }
    }

    fn placement(r: &mut Reader, words: &mut Words) -> Placement {
        let (territory, kind) = (r.list("BuildRestrictions/Territory"), r.text("BuildRestrictions/PlacementType"));
        let allowed = |name: &str| territory.iter().any(|t| t == name);
        Placement {
            category: r.text("BuildRestrictions/Category").to_owned(),
            on_shore: kind == "shore",
            in_shallows: kind == "land-shore",
            own: allowed("own"),
            ally: allowed("ally"),
            neutral: allowed("neutral"),
            enemy: allowed("enemy"),
            distance: r.has("BuildRestrictions/Distance").then(|| (Classes::read(r.text("BuildRestrictions/Distance/FromClass"), words), r.or_zero("BuildRestrictions/Distance/MinDistance"), r.optional("BuildRestrictions/Distance/MaxDistance"))),
        }
    }

    /// Sort for which a limit can apply.
    pub fn sort(&self) -> Option<&str> {
        self.training_category.as_deref().or(self.placement.as_ref().map(|p| p.category.as_str()))
    }

    pub fn is(&self, class: Word) -> bool {
        self.classes.binary_search(&class).is_ok()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn class_conditions() {
        let mut words = Words::default();
        let mut soldier: Vec<Word> = ["Infantry", "Melee", "Soldier"].iter().map(|w| words.number(w)).collect();
        soldier.sort();
        for (condition, expected) in [("Infantry", true), ("Cavalry", false), ("Infantry+Melee", true), ("Infantry+Ranged Soldier", true), ("Infantry+!Melee", false), ("!Cavalry", true), ("", false)] {
            assert_eq!(Classes::read(condition, &mut words).matches(&soldier), expected, "{condition}");
        }
    }
}
