//! Judgements about kinds: how strong somebody is and what they are good for.
use crate::classes::{Class, Numbers};
use crate::config::DAMAGE_WEIGHTS;
use crate::game::{Game, attack};
use crate::place::number;
use sim::arms::{Attack, Form};
use sim::kind::Kind;

pub fn is_siege(classes: &Numbers, kind: &Kind) -> bool {
    classes.is(kind, Class::Siege) || classes.is(kind, Class::Elephant) && classes.is(kind, Class::Melee)
}

/// Factor on the effect of an attack against a certain target.
pub fn bonus(attack: &Attack, target: &Kind) -> f64 {
    attack.effect.bonuses.iter().filter(|(classes, _)| classes.matches(&target.classes)).map(|(_, factor)| number(*factor)).product()
}

/// How well somebody captures, against a certain target.
pub fn capture_strength(kind: &Kind, target: &Kind) -> f64 {
    attack(kind, Form::Capture).map_or(0.0, |a| number(a.effect.capture) * bonus(a, target))
}

/// Something like damage in a second times health. With `against` also bonuses against a class count.
pub fn strength(g: &Game, kind: &Kind, against: Option<Class>) -> f64 {
    let attacks: Vec<&Attack> = kind.arms.attacks.iter().filter(|a| a.form != Form::Slaughter).collect();
    if attacks.is_empty() {
        return 0.0;
    }
    let weighted = |damage: &[sim::fixed::Fixed; 5]| DAMAGE_WEIGHTS.iter().zip(damage).map(|(weight, d)| weight * number(*d) / 4.0).sum::<f64>();
    let mut total = kind.arms.resistance.as_ref().map_or(0.0, |r| weighted(&r.damage));
    for attack in attacks {
        let class = against.and_then(|class| g.world.kinds.words.find(class.name()));
        let factor = class.and_then(|class| attack.effect.bonuses.iter().find(|(classes, _)| classes.matches(&[class]))).map_or(1.0, |(_, factor)| number(*factor));
        total += weighted(&attack.effect.damage) * factor + number(attack.max) * 0.0125;
        total += (f64::from(attack.repeat) - f64::from(attack.prepare)) / 100_000.0;
    }
    total * kind.health.as_ref().map_or(1.0, |h| number(h.max)) / 100.0
}

/// Whether a kind can attack objects of a class at all.
pub fn can_attack_class(g: &Game, kind: &Kind, class: Class) -> bool {
    let word = g.world.kinds.words.find(class.name());
    kind.arms.attacks.iter().filter(|a| a.form != Form::Slaughter).any(|a| word.is_none_or(|w| !a.restricted.matches(&[w])))
}

pub fn can_capture(attacker: &Kind, target: &Kind) -> bool {
    target.capture.is_some() && attack(attacker, Form::Capture).is_some_and(|a| !a.restricted.matches(&target.classes))
}

/// Whether somebody can attack a target at all, by taking it over if `may_capture`.
pub fn can_attack(attacker: &Kind, target: &Kind, may_capture: bool) -> bool {
    let can_hurt = |a: &Attack| a.form != Form::Capture && !a.restricted.matches(&target.classes);
    may_capture && can_capture(attacker, target) || target.health.is_some() && attacker.arms.attacks.iter().any(can_hurt)
}
