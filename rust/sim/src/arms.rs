//! Values for fighting, healing, trading and everything else a unit or building can do besides work.
use crate::fixed::{Fixed, PI};
use crate::kind::{Amounts, Classes, Reader, Word, Words};
use data::modifications::Requirement;
use data::node::Node;

pub const DAMAGES: [&str; 5] = ["Hack", "Pierce", "Crush", "Fire", "Poison"];
pub type Damage = [Fixed; 5];

/// Order in which attacks are preferred, from last to first choice.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash, serde::Serialize, serde::Deserialize)]
pub enum Form {
    Slaughter,
    Capture,
    Melee,
    Ranged,
}

pub const FORMS: [(Form, &str); 4] = [(Form::Slaughter, "Slaughter"), (Form::Capture, "Capture"), (Form::Melee, "Melee"), (Form::Ranged, "Ranged")];

/// Lasting damage such as fire or poison.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Status {
    pub name: Word,
    pub damage: Damage,
    /// Milliseconds.
    pub duration: u32,
    pub interval: u32,
}

/// What a hit does.
#[derive(Clone, Debug, Default, serde::Serialize, serde::Deserialize)]
pub struct Effect {
    pub damage: Damage,
    pub capture: Fixed,
    pub statuses: Vec<Status>,
    /// Factors against certain classes.
    pub bonuses: Vec<(Classes, Fixed)>,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Splash {
    pub effect: Effect,
    pub range: Fixed,
    /// Only straight ahead instead of all around.
    pub linear: bool,
    pub hits_friends: bool,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Projectile {
    pub speed: Fixed,
    pub gravity: Fixed,
    pub spread: Fixed,
    pub hits_friends: bool,
    pub launch_height: Fixed,
    pub actor: String,
    pub impact_actor: String,
    pub impact_seconds: Fixed,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Attack {
    pub form: Form,
    pub name: String,
    pub min: Fixed,
    pub max: Fixed,
    /// Height from which it is shot; gives more range.
    pub origin: Fixed,
    pub prepare: u32,
    pub repeat: u32,
    pub effect: Effect,
    /// The first matching entry counts, the earlier the better.
    pub preferred: Vec<Classes>,
    pub restricted: Classes,
    pub splash: Option<Splash>,
    pub projectile: Option<Projectile>,
}

/// Every point of resistance takes away a tenth of what is left of the damage.
#[derive(Clone, Debug, Default, serde::Serialize, serde::Deserialize)]
pub struct Resistance {
    pub damage: Damage,
    pub capture: Fixed,
    /// Name, chance to block it and factor on its duration.
    pub statuses: Vec<(Word, Fixed, Fixed)>,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Healer {
    pub health: Fixed,
    pub interval: u32,
    pub range: Fixed,
    pub heals: Classes,
    pub ignores: Classes,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, serde::Serialize, serde::Deserialize)]
pub enum Stance {
    Violent,
    Aggressive,
    Defensive,
    Passive,
    Standground,
    Skittish,
    PassiveDefensive,
    None,
}

impl Stance {
    pub fn read(name: &str) -> Option<Self> {
        Some(match name {
            "violent" => Self::Violent,
            "aggressive" => Self::Aggressive,
            "defensive" => Self::Defensive,
            "passive" => Self::Passive,
            "standground" => Self::Standground,
            "skittish" => Self::Skittish,
            "passive-defensive" => Self::PassiveDefensive,
            "none" => Self::None,
            _ => return None,
        })
    }
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Behaviour {
    pub stance: Stance,
    pub flee_distance: Fixed,
    pub can_guard: bool,
    pub can_patrol: bool,
    pub patrol_wait: u32,
    pub formations: Vec<String>,
    /// Animals: how far they wander and for how long they walk and graze.
    pub roaming: Option<Roaming>,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Roaming {
    pub distance: Fixed,
    pub walk: (u32, u32),
    pub feed: (u32, u32),
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Promotion {
    pub kind: String,
    pub experience: Fixed,
    pub trickle: Fixed,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Turret {
    pub name: String,
    pub place: [Fixed; 3],
    pub angle: Option<Fixed>,
    pub kind: Option<String>,
    pub accepts: Option<Classes>,
    pub ejectable: bool,
}

/// Arrows shot by a building.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Arrows {
    pub default: i32,
    pub per_soldier: Fixed,
    pub most: Option<i32>,
    pub soldiers: Classes,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Upgrade {
    pub name: String,
    pub kind: String,
    pub cost: Amounts,
    pub seconds: Fixed,
    pub icon: String,
    pub tooltip: String,
    pub requirement: Requirement,
    pub variant: String,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Pack {
    pub kind: String,
    pub is_packed: bool,
    pub milliseconds: u32,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Market {
    pub land: bool,
    pub naval: bool,
    pub foreign_bonus: Fixed,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Trickle {
    pub rates: Amounts,
    pub interval: u32,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Decay {
    pub rate: Fixed,
    pub in_enemy_land: bool,
    pub in_neutral_land: bool,
}

/// What `Loot` brings to a looter: factor and extra amount for every resource.
#[derive(Clone, Copy, Debug, serde::Serialize, serde::Deserialize)]
pub struct Looter {
    pub factor: Amounts,
    pub extra: Amounts,
}

#[derive(Clone, Copy, Debug, Default, serde::Serialize, serde::Deserialize)]
pub struct Visibility {
    pub stays_in_fog: bool,
    pub always_visible: bool,
}

/// All values of this file.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Arms {
    pub attacks: Vec<Attack>,
    pub resistance: Option<Resistance>,
    pub site_resistance: Resistance,
    pub on_death: Option<Splash>,
    pub healer: Option<Healer>,
    pub behaviour: Option<Behaviour>,
    pub promotion: Option<Promotion>,
    pub auras: Vec<String>,
    pub turrets: Vec<Turret>,
    pub arrows: Option<Arrows>,
    pub upgrades: Vec<Upgrade>,
    pub pack: Option<Pack>,
    pub trader: Option<(Fixed, Fixed)>,
    pub market: Option<Market>,
    pub treasure: Option<(Amounts, u32)>,
    pub treasure_range: Option<Fixed>,
    pub trickle: Option<Trickle>,
    pub decay: Option<Decay>,
    pub looter: Option<Looter>,
    pub gate_range: Option<Fixed>,
    pub visibility: Visibility,
    pub can_be_bribed: bool,
    /// Distances to raise the alarm, to look for shelter and to end the alarm, and who runs.
    pub alarm: Option<(Fixed, Fixed, Fixed, Classes)>,
}

fn names(node: Option<&Node>) -> Vec<String> {
    node.map(|n| n.children.keys().filter(|k| !k.starts_with('@')).cloned().collect()).unwrap_or_default()
}

fn damage(r: &Reader, path: &str) -> Damage {
    DAMAGES.map(|d| r.or_zero(&format!("{path}/Damage/{d}")))
}

fn effect(r: &mut Reader, path: &str, words: &mut Words) -> Effect {
    let statuses = names(r.node.get(&format!("{path}/ApplyStatus"))).into_iter().map(|name| {
        let at = format!("{path}/ApplyStatus/{name}");
        Status { name: words.number(&name), damage: damage(r, &at), duration: r.milliseconds(&format!("{at}/Duration")), interval: r.milliseconds(&format!("{at}/Interval")) }
    });
    let statuses = statuses.collect();
    let bonuses = names(r.node.get(&format!("{path}/Bonuses"))).into_iter().map(|name| {
        let at = format!("{path}/Bonuses/{name}");
        (Classes::read(r.text(&format!("{at}/Classes")), words), r.number(&format!("{at}/Multiplier")))
    });
    let bonuses = bonuses.collect();
    Effect { damage: damage(r, path), capture: r.or_zero(&format!("{path}/Capture")), bonuses, statuses }
}

fn splash(r: &mut Reader, path: &str, words: &mut Words) -> Option<Splash> {
    r.has(path).then(|| Splash { effect: effect(r, path, words), range: r.number(&format!("{path}/Range")), linear: r.text(&format!("{path}/Shape")) == "Linear", hits_friends: r.flag(&format!("{path}/FriendlyFire")) })
}

fn resistance(r: &mut Reader, path: &str, words: &mut Words) -> Resistance {
    let statuses = names(r.node.get(&format!("{path}/ApplyStatus"))).into_iter().map(|name| {
        let at = format!("{path}/ApplyStatus/{name}");
        (words.number(&name), r.or_zero(&format!("{at}/BlockChance")), r.optional(&format!("{at}/Duration")).unwrap_or(Fixed::ONE))
    });
    Resistance { statuses: statuses.collect(), damage: damage(r, path), capture: r.or_zero(&format!("{path}/Capture")) }
}

fn attack(r: &mut Reader, form: Form, name: &str, words: &mut Words) -> Attack {
    let path = format!("Attack/{name}");
    let at = |field: &str| format!("{path}/{field}");
    Attack {
        form,
        name: r.text(&at("AttackName")).to_owned(),
        min: r.or_zero(&at("MinRange")),
        max: r.number(&at("MaxRange")),
        origin: r.or_zero(&at("Origin/Y")),
        prepare: r.milliseconds(&at("PrepareTime")),
        repeat: if r.has(&at("RepeatTime")) { r.milliseconds(&at("RepeatTime")).max(1) } else { 1000 },
        effect: effect(r, &path, words),
        preferred: r.list(&at("PreferredClasses")).iter().map(|c| Classes::read(c, words)).collect(),
        restricted: Classes::read(r.text(&at("RestrictedClasses")), words),
        splash: splash(r, &at("Splash"), words),
        projectile: r.has(&at("Projectile")).then(|| Projectile {
            speed: r.number(&at("Projectile/Speed")),
            gravity: r.number(&at("Projectile/Gravity")),
            spread: r.number(&at("Projectile/Spread")),
            hits_friends: r.flag(&at("Projectile/FriendlyFire")),
            launch_height: r.or_zero(&at("Projectile/LaunchPoint/@y")),
            actor: r.text(&at("Projectile/ActorName")).to_owned(),
            impact_actor: r.text(&at("Projectile/ImpactActorName")).to_owned(),
            impact_seconds: r.or_zero(&at("Projectile/ImpactAnimationLifetime")),
        }),
    }
}

fn behaviour(r: &mut Reader) -> Behaviour {
    let stance = r.text("UnitAI/DefaultStance");
    Behaviour {
        stance: Stance::read(stance).unwrap_or_else(|| {
            r.complain(format!("unknown stance '{stance}'"));
            Stance::None
        }),
        flee_distance: r.or_zero("UnitAI/FleeDistance"),
        can_guard: r.flag("UnitAI/CanGuard"),
        can_patrol: r.flag("UnitAI/CanPatrol"),
        patrol_wait: (r.or_zero("UnitAI/PatrolWaitTime") * 1000).floor() as u32,
        formations: r.list("UnitAI/Formations"),
        roaming: r.has("UnitAI/RoamDistance").then(|| Roaming { distance: r.number("UnitAI/RoamDistance"), walk: (r.milliseconds("UnitAI/RoamTimeMin"), r.milliseconds("UnitAI/RoamTimeMax")), feed: (r.milliseconds("UnitAI/FeedTimeMin"), r.milliseconds("UnitAI/FeedTimeMax")) }),
    }
}

fn turrets(r: &mut Reader, words: &mut Words) -> Vec<Turret> {
    names(r.node.get("TurretHolder/TurretPoints")).into_iter().map(|name| {
        let at = |field: &str| format!("TurretHolder/TurretPoints/{name}/{field}");
        Turret {
            place: ["X", "Y", "Z"].map(|axis| r.or_zero(&at(axis))),
            // Degrees in the data.
            angle: r.optional(&at("Angle")).map(|a| a.mul_div(PI, Fixed::int(180))),
            kind: r.node.text_at(&at("Template")).map(str::to_owned),
            accepts: r.has(&at("AllowedClasses")).then(|| Classes::read(r.text(&at("AllowedClasses")), words)),
            ejectable: !r.has(&at("Ejectable")) || r.flag(&at("Ejectable")),
            name: name.clone(),
        }
    }).collect()
}

fn upgrades(r: &mut Reader) -> Vec<Upgrade> {
    names(r.node.get("Upgrade")).into_iter().filter(|n| r.has(&format!("Upgrade/{n}/Entity"))).collect::<Vec<_>>().into_iter().map(|name| {
        let at = |field: &str| format!("Upgrade/{name}/{field}");
        Upgrade {
            kind: r.text(&at("Entity")).to_owned(),
            cost: r.amounts(&at("Cost")),
            seconds: r.or_zero(&at("Time")),
            icon: r.text(&at("Icon")).to_owned(),
            tooltip: r.text(&at("Tooltip")).to_owned(),
            requirement: r.node.get(&at("Requirements")).map_or(Requirement::All(Vec::new()), Requirement::from_node),
            variant: r.text(&at("Variant")).to_owned(),
            name: name.clone(),
        }
    }).collect()
}

impl Arms {
    pub(crate) fn read(r: &mut Reader, words: &mut Words) -> Self {
        let trade = r.list("Market/TradeType");
        let decay = r.list("TerritoryDecay/Territory");
        let distance = |r: &Reader, path: &str| r.optional(path).unwrap_or(Fixed::int(-1));
        Self {
            attacks: FORMS.iter().filter(|(_, name)| r.has(&format!("Attack/{name}"))).collect::<Vec<_>>().into_iter().map(|&(form, name)| attack(r, form, name, words)).collect(),
            resistance: r.has("Resistance").then(|| resistance(r, "Resistance/Entity", words)),
            site_resistance: resistance(r, "Resistance/Foundation", words),
            on_death: splash(r, "DeathDamage", words),
            healer: r.has("Heal").then(|| Healer { health: r.number("Heal/Health"), interval: r.milliseconds("Heal/Interval").max(1), range: r.number("Heal/Range"), heals: Classes::read(r.text("Heal/HealableClasses"), words), ignores: Classes::read(r.text("Heal/UnhealableClasses"), words) }),
            behaviour: r.has("UnitAI").then(|| behaviour(r)),
            promotion: r.has("Promotion/Entity").then(|| Promotion { kind: r.text("Promotion/Entity").to_owned(), experience: r.number("Promotion/RequiredXp"), trickle: r.or_zero("Promotion/TrickleRate") }),
            auras: r.list("Auras"),
            turrets: turrets(r, words),
            arrows: r.has("BuildingAI").then(|| Arrows { default: r.number("BuildingAI/DefaultArrowCount").round(), per_soldier: r.or_zero("BuildingAI/GarrisonArrowMultiplier"), most: r.optional("BuildingAI/MaxArrowCount").map(Fixed::round), soldiers: Classes::read(r.text("BuildingAI/GarrisonArrowClasses"), words) }),
            upgrades: upgrades(r),
            pack: r.has("Pack/Entity").then(|| Pack { kind: r.text("Pack/Entity").to_owned(), is_packed: r.text("Pack/State") == "packed", milliseconds: r.milliseconds("Pack/Time") }),
            trader: r.has("Trader").then(|| (r.number("Trader/GainMultiplier"), r.or_zero("Trader/GarrisonGainMultiplier"))),
            market: r.has("Market").then(|| Market { land: trade.iter().any(|t| t == "land"), naval: trade.iter().any(|t| t == "naval"), foreign_bonus: r.or_zero("Market/InternationalBonus") }),
            treasure: r.has("Treasure").then(|| (r.amounts("Treasure/Resources"), r.milliseconds("Treasure/CollectTime"))),
            treasure_range: r.optional("TreasureCollector/MaxDistance"),
            trickle: r.has("ResourceTrickle").then(|| Trickle { rates: r.amounts("ResourceTrickle/Rates"), interval: r.milliseconds("ResourceTrickle/Interval").max(1) }),
            decay: r.has("TerritoryDecay").then(|| Decay { rate: r.number("TerritoryDecay/DecayRate"), in_enemy_land: decay.iter().any(|d| d == "enemy"), in_neutral_land: decay.iter().any(|d| d == "neutral") }),
            looter: r.has("Looter").then(|| Looter { factor: crate::kind::RESOURCES.map(|n| r.optional(&format!("Looter/Resource/{n}/Factor")).unwrap_or(Fixed::ONE)), extra: crate::kind::RESOURCES.map(|n| r.or_zero(&format!("Looter/Resource/{n}/Extra"))) }),
            gate_range: r.optional("Gate/PassRange"),
            visibility: Visibility { stays_in_fog: r.flag("Visibility/RetainInFog"), always_visible: r.flag("Visibility/AlwaysVisible") },
            can_be_bribed: r.flag("VisionSharing/Bribable"),
            alarm: r.has("AlertRaiser").then(|| (distance(r, "AlertRaiser/RaiseAlertRange"), distance(r, "AlertRaiser/SearchRange"), distance(r, "AlertRaiser/EndOfAlertRange"), Classes::read(r.text("AlertRaiser/List"), words))),
        }
    }

    pub fn attack(&self, form: Form) -> Option<&Attack> {
        self.attacks.iter().find(|a| a.form == form)
    }
}
