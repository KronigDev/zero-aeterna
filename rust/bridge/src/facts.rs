//! Answers to the questions of the user interface: values of objects, kinds, technologies and players.
use data::modifications::{Change, Requirement};
use godot::prelude::*;
use sim::arms::{Attack, DAMAGES, Effect, FORMS, Resistance};
use sim::fixed::{Fixed, Long};
use sim::kind::{Amounts, Kind, RESOURCES, Shape};
use sim::obstacles::Id;
use sim::players::State;
use sim::research::Offer;
use sim::town::{Batch, Job};
use sim::world::{Object, World};

type Facts = VarDictionary;

fn text(value: impl AsRef<str>) -> GString {
    GString::from(value.as_ref())
}

fn texts<S: AsRef<str>>(values: impl IntoIterator<Item = S>) -> PackedStringArray {
    values.into_iter().map(|v| text(v)).collect()
}

pub fn numbers(values: impl IntoIterator<Item = Id>) -> PackedInt32Array {
    values.into_iter().map(|v| v as i32).collect()
}

fn amounts(values: &Amounts) -> PackedFloat32Array {
    values.iter().map(|v| v.to_f32()).collect()
}

fn list(values: impl IntoIterator<Item = Facts>) -> Array<VarDictionary> {
    values.into_iter().collect()
}

fn seconds(microseconds: u64) -> f64 {
    microseconds as f64 / 1e6
}

fn damages(values: &[Fixed; 5]) -> Facts {
    let mut facts = Facts::new();
    for (name, value) in DAMAGES.iter().zip(values).filter(|(_, v)| **v != Fixed::ZERO) {
        facts.set(*name, value.to_f32());
    }
    facts
}

fn classes(world: &World, classes: &sim::kind::Classes) -> GString {
    text(classes.text(&world.kinds.words))
}

fn effect(world: &World, effect: &Effect) -> Facts {
    let bonuses = effect.bonuses.iter().map(|(who, factor)| vdict! { "classes" => &classes(world, who), "factor" => factor.to_f32() });
    let statuses = effect.statuses.iter().map(|s| vdict! { "name" => &text(world.kinds.words.text(s.name)), "damage" => &damages(&s.damage), "seconds" => f64::from(s.duration) / 1000.0, "interval" => f64::from(s.interval) / 1000.0 });
    vdict! { "damage" => &damages(&effect.damage), "capture" => effect.capture.to_f32(), "bonuses" => &list(bonuses), "statuses" => &list(statuses) }
}

fn attack(world: &World, attack: &Attack) -> Facts {
    let mut facts = effect(world, &attack.effect);
    let form = FORMS.iter().find(|f| f.0 == attack.form).map_or("", |f| f.1);
    facts.set("form", &text(form.to_lowercase()));
    facts.set("name", &text(&attack.name));
    facts.set("min", attack.min.to_f32());
    facts.set("max", attack.max.to_f32());
    facts.set("origin", attack.origin.to_f32());
    facts.set("prepare", f64::from(attack.prepare) / 1000.0);
    facts.set("repeat", f64::from(attack.repeat) / 1000.0);
    facts.set("preferred", &attack.preferred.iter().map(|c| classes(world, c)).collect::<PackedStringArray>());
    if let Some(splash) = &attack.splash {
        let mut around = effect(world, &splash.effect);
        around.set("range", splash.range.to_f32());
        around.set("linear", splash.linear);
        around.set("friendly_fire", splash.hits_friends);
        facts.set("splash", &around);
    }
    if let Some(projectile) = &attack.projectile {
        facts.set("spread", projectile.spread.to_f32());
        facts.set("speed", projectile.speed.to_f32());
        facts.set("friendly_fire", projectile.hits_friends);
    }
    facts
}

fn resistance(resistance: &Resistance) -> Facts {
    vdict! { "damage" => &damages(&resistance.damage), "capture" => resistance.capture.to_f32() }
}

/// Every single condition with what is there and whether it is enough.
fn requirement(world: &World, player: u8, wanted: &Requirement, into: &mut Array<VarDictionary>) {
    let owner = &world.players[player as usize];
    match wanted {
        Requirement::All(parts) | Requirement::Any(parts) => parts.iter().for_each(|p| requirement(world, player, p, into)),
        Requirement::Tech(name) => {
            let title = world.kinds.technologies.get(name).map_or(name.as_str(), |t| t.generic_name.as_str());
            into.push(&vdict! { "what" => "technology", "name" => &text(name), "title" => &text(title), "met" => owner.researched.contains(name) });
        }
        Requirement::Count(class, count) => {
            let have = world.kinds.words.find(class).map_or(0, |c| owner.number_of(c));
            into.push(&vdict! { "what" => "count", "name" => &text(class), "need" => i64::from(*count), "have" => i64::from(have), "met" => have >= *count });
        }
        Requirement::Variants(class, count) => {
            let have = world.kinds.words.find(class).and_then(|c| owner.class_counts.get(&c)).map_or(0, |c| c.1.len() as u32);
            into.push(&vdict! { "what" => "variants", "name" => &text(class), "need" => i64::from(*count), "have" => i64::from(have), "met" => have >= *count });
        }
        Requirement::Civ(_) | Requirement::NotCiv(_) | Requirement::NotTech(_) => {}
    }
}

/// Everything about a kind for tooltips, build menus and the panel of the selection.
fn describe(world: &World, kind: &Kind) -> Facts {
    let words = &world.kinds.words;
    let mut facts = vdict! {
        "kind" => &text(&kind.name),
        "group" => &text(&kind.group),
        "civ" => &text(&kind.civ),
        "generic" => &text(&kind.generic_name),
        "specific" => &text(&kind.specific_name),
        "icon" => &text(&kind.icon),
        "tooltip" => &text(&kind.tooltip),
        "classes" => &texts(kind.classes.iter().map(|c| words.text(*c))),
        "visible_classes" => &texts(&kind.visible_classes),
        "actor" => &text(&kind.look.actor),
        "vision" => kind.vision.to_f32(),
        "height" => kind.height.to_f32(),
        "moves" => kind.motion.is_some(),
        "undeletable" => kind.undeletable,
        "controllable" => kind.controllable,
        "attacks" => &list(kind.arms.attacks.iter().map(|a| attack(world, a))),
        "auras" => &list(kind.arms.auras.iter().filter_map(|name| world.kinds.aura_rules(name)).map(|a| vdict! { "name" => &text(&a.name), "description" => &text(&a.description), "radius" => a.radius })),
        "loot" => &amounts(&kind.loot),
        "experience" => kind.experience.to_f32(),
        "population_bonus" => kind.population_bonus,
        "formations" => &texts(&kind.formations),
        "sounds" => &kind.look.sounds.iter().map(|(k, v)| (text(k), text(v))).fold(Facts::new(), |mut d, (k, v)| { d.set(&k, &v); d }),
        "rally_marker" => &text(&kind.look.rally_marker),
    };
    match kind.footprint {
        Some(Shape::Circle(radius)) => facts.set("radius", radius.to_f32()),
        Some(Shape::Square(width, depth)) => facts.set("size", Vector2::new(width.to_f32(), depth.to_f32())),
        None => {}
    }
    if let Some(cost) = &kind.cost {
        facts.set("cost", &amounts(&cost.resources));
        facts.set("population", cost.population);
        facts.set("time", cost.seconds.to_f32());
    }
    if let Some(health) = &kind.health {
        facts.set("max_health", health.max.to_f32());
        facts.set("regeneration", health.regeneration.to_f32());
        facts.set("idle_regeneration", health.idle_regeneration.to_f32());
    }
    if let Some(shield) = &kind.arms.resistance {
        facts.set("resistance", &resistance(shield));
    }
    if let Some(motion) = &kind.motion {
        facts.set("walk_speed", motion.walk_speed.to_f32());
        facts.set("run_speed", (motion.walk_speed * motion.run_multiplier).to_f32());
        facts.set("acceleration", motion.acceleration.to_f32());
    }
    if let Some(gatherer) = &kind.gatherer {
        let mut rates = Facts::new();
        for (good, rate) in &gatherer.rates {
            rates.set(&text(format!("{}.{}", RESOURCES[good.resource as usize], words.text(good.detail))), rate.to_f32());
        }
        facts.set("gather_rates", &rates);
        facts.set("capacities", &amounts(&gatherer.capacities));
    }
    if let Some(supply) = &kind.supply {
        facts.set("supply", &vdict! {
            "resource" => &text(RESOURCES[supply.good.resource as usize]),
            "detail" => &text(words.text(supply.good.detail)),
            "max" => supply.max.map_or(f32::INFINITY, |m| m.to_f32()),
            "max_gatherers" => supply.max_gatherers as i64,
            "kill_first" => supply.kill_first,
            "diminishing" => supply.diminishing_returns.map_or(1.0, |d| d.to_f32()),
        });
    }
    if let Some(site) = &kind.dropsite {
        facts.set("accepts", &texts(RESOURCES.iter().enumerate().filter(|(i, _)| site.accepts[*i]).map(|(_, r)| *r)));
    }
    if let Some((speed, _)) = &kind.builder {
        facts.set("build_rate", speed.to_f32());
    }
    if let Some(garrison) = &kind.garrison {
        facts.set("garrison", &vdict! { "max" => garrison.max.to_f32(), "heal" => garrison.heal.to_f32(), "accepts" => &classes(world, &garrison.accepts), "range" => garrison.loading_range.to_f32() });
    }
    if let Some(size) = kind.garrison_size {
        facts.set("garrison_size", size.to_f32());
    }
    if !kind.arms.turrets.is_empty() {
        facts.set("turrets", kind.arms.turrets.len() as i64);
    }
    if let Some(arrows) = &kind.arms.arrows {
        facts.set("arrows", &vdict! { "default" => arrows.default, "per_soldier" => arrows.per_soldier.to_f32(), "most" => arrows.most.unwrap_or(-1), "soldiers" => &classes(world, &arrows.soldiers) });
    }
    if let Some(healer) = &kind.arms.healer {
        facts.set("heal", &vdict! { "health" => healer.health.to_f32(), "interval" => f64::from(healer.interval) / 1000.0, "range" => healer.range.to_f32(), "heals" => &classes(world, &healer.heals) });
    }
    if let Some(territory) = &kind.territory {
        facts.set("territory", &vdict! { "root" => territory.root, "radius" => territory.radius.to_f32() });
    }
    if let Some(capture) = &kind.capture {
        facts.set("capture_points", capture.points.to_f32());
    }
    if let Some(trickle) = &kind.arms.trickle {
        facts.set("trickle", &vdict! { "rates" => &amounts(&trickle.rates), "interval" => f64::from(trickle.interval) / 1000.0 });
    }
    if let Some((worth, _)) = &kind.arms.treasure {
        facts.set("treasure", &amounts(worth));
    }
    if let Some(promotion) = &kind.arms.promotion {
        facts.set("promotion", &vdict! { "kind" => &text(&promotion.kind), "experience" => promotion.experience.to_f32() });
    }
    if let Some(placement) = &kind.placement {
        let mut lands = Vec::new();
        [("own", placement.own), ("ally", placement.ally), ("neutral", placement.neutral), ("enemy", placement.enemy)].iter().filter(|l| l.1).for_each(|l| lands.push(l.0));
        let mut facts_of_place = vdict! { "category" => &text(&placement.category), "shore" => placement.on_shore, "lands" => &texts(lands) };
        if let Some((who, least, most)) = &placement.distance {
            facts_of_place.set("distance_to", &classes(world, who));
            facts_of_place.set("distance_min", least.to_f32());
            facts_of_place.set("distance_max", most.map_or(0.0, |m| m.to_f32()));
        }
        facts.set("placement", &facts_of_place);
    }
    if let Some(looter) = &kind.arms.looter {
        facts.set("loot_factor", &amounts(&looter.factor));
    }
    facts
}

pub fn kind(world: &mut World, name: &str, player: u8) -> Facts {
    let Ok(kind) = world.kinds.of(name, player, &[]) else { return Facts::new() };
    let mut facts = describe(world, &kind);
    // A set of walls looks like its long piece.
    if kind.look.actor.is_empty() && let Some(set) = world.wall_set(name) && let Ok(long) = world.kinds.of(&set.long, player, &[]) {
        facts.set("actor", &text(&long.look.actor));
    }
    let mut conditions = Array::new();
    requirement(world, player, &kind.requirement, &mut conditions);
    facts.set("requirements", &conditions);
    let owner = &world.players[player as usize];
    facts.set("met", world.fulfils(player, &kind.requirement) && !owner.disabled_kinds.contains(name));
    let sort = kind.training_category.clone().or_else(|| kind.placement.as_ref().map(|p| p.category.clone()));
    if let Some(sort) = sort && let Some(limit) = owner.limit(&sort) {
        facts.set("limit", &vdict! { "sort" => &text(&sort), "most" => limit, "have" => owner.sort_counts.get(&sort).copied().unwrap_or(0) });
    }
    if let Some(most) = kind.match_limit {
        facts.set("match_limit", &vdict! { "most" => most, "have" => owner.match_counts.get(name).copied().unwrap_or(0) });
    }
    facts
}

pub fn technology(world: &World, name: &str, player: u8, building: Option<Id>) -> Facts {
    let Some(technology) = world.kinds.technologies.get(name) else { return Facts::new() };
    let owner = &world.players[player as usize];
    let mut conditions = Array::new();
    requirement(world, player, &technology.requirement, &mut conditions);
    let (price, time) = building.and_then(|b| world.research_price(b, name)).unwrap_or((technology.cost.map(Fixed::int), Long::int(i64::from(technology.seconds) * 1000)));
    let changes = technology.modifications.iter().map(|m| {
        let change = match &m.change {
            Change::Multiply(by) => format!("*{}", by.text()),
            Change::Add(by) => format!("+{}", by.text()),
            Change::Replace(by) => format!("={by}"),
        };
        text(format!("{} {change} {}", m.value, m.affects.iter().map(|a| a.join("+")).collect::<Vec<_>>().join(" ")))
    });
    vdict! {
        "name" => &text(name),
        "generic" => &text(&technology.generic_name),
        "specific" => &text(technology.specific_names.get(&owner.civ).map_or("", String::as_str)),
        "description" => &text(&technology.description),
        "tooltip" => &text(&technology.tooltip),
        "icon" => &text(&technology.icon),
        "cost" => &amounts(&price),
        "time" => time.to_f64() / 1000.0,
        "requirement_text" => &text(&technology.requirement_text),
        "requirements" => &conditions,
        "met" => world.can_research(player, name),
        "researched" => owner.researched.contains(name),
        "running" => owner.in_progress.contains(name),
        "changes" => &changes.collect::<PackedStringArray>(),
    }
}

fn batch(world: &World, object: &Object, batch: &Batch) -> Facts {
    let mut facts = vdict! { "number" => i64::from(batch.number), "price" => &amounts(&batch.price), "started" => batch.started, "left" => batch.left.to_f64() / 1000.0, "total" => batch.total.to_f64() / 1000.0 };
    match &batch.job {
        Job::Units(kind, count) => {
            facts.set("kind", &text(&kind.name));
            facts.set("icon", &text(&kind.icon));
            facts.set("title", &text(&kind.generic_name));
            facts.set("count", *count);
            let owner = &world.players[object.owner as usize];
            facts.set("blocked", !batch.started && owner.training_blocked);
        }
        Job::Research(name) => {
            facts.set("technology", &text(&**name));
            if let Some(technology) = world.kinds.technologies.get(&**name) {
                facts.set("icon", &text(&technology.icon));
                facts.set("title", &text(&technology.generic_name));
            }
        }
    }
    facts
}

/// The state of a single object. What others may not know is left out.
pub fn object(world: &mut World, id: Id, viewer: Option<u8>) -> Facts {
    let Some((kind, owner)) = world.object(id).map(|o| (o.kind.clone(), o.owner)) else { return Facts::new() };
    let mut facts = describe(world, &kind);
    let controls = viewer.is_none_or(|v| world.controls(v, id));
    let friend = viewer.is_none_or(|v| v == owner || world.is_mutual_ally(v, owner));
    let object = world.object(id).unwrap();
    facts.set("id", i64::from(id));
    facts.set("owner", i64::from(owner));
    facts.set("controls", controls);
    facts.set("health", object.health.to_f32());
    if let Some(place) = world.place_in_world(id) {
        facts.set("place", Vector3::new(place.x.to_f32(), world.height(id).to_f32(), -place.z.to_f32()));
    }
    let capture: PackedFloat32Array = object.fight.points.iter().map(|p| p.to_f32()).collect();
    facts.set("capture", &capture);
    let share = object.health.to_f32() / kind.health.as_ref().map_or(1.0, |h| h.max.to_f32()).max(0.001);
    if object.foundation.is_some() || kind.repair_ratio.is_some() && share > 0.0 && share < 1.0 {
        let rate: f32 = object.builders.iter().map(|b| b.1.to_f32()).sum();
        let people = object.builders.len() as i64;
        let whole = kind.cost.as_ref().map_or(0.0, |c| c.seconds.to_f32()) * (1.0 - share);
        // Many hands: the sum of all speeds, but each additional one counts for less.
        let speed = |rate: f32, people: i64| rate * (people as f32).powf(0.7) / people.max(1) as f32;
        let (left, with_another) = (if people > 0 { whole / speed(rate, people).max(0.001) } else { -1.0 }, whole / speed(rate + 1.0, people + 1));
        match &object.foundation {
            Some(site) => facts.set("site", &vdict! { "progress" => share, "begun" => site.begun, "builders" => people, "left" => left, "with_another" => with_another }),
            None => {
                let ratio = kind.repair_ratio.map_or(1.0, |r| r.to_f32());
                facts.set("repairs", &vdict! { "builders" => people, "left" => left * ratio, "with_another" => with_another * ratio });
            }
        }
    }
    let mut effects: Vec<&str> = object.fight.burning.iter().map(|b| world.kinds.words.text(b.name)).collect();
    effects.sort_unstable();
    effects.dedup();
    facts.set("effects", &texts(effects));
    if let (Some(stock), Some(supply)) = (&object.stock, &kind.supply) {
        facts.set("stock", &vdict! { "amount" => stock.amount.map_or(f32::INFINITY, |a| a.to_f32()), "gatherers" => stock.gatherers.len() as i64, "most" => supply.max_gatherers as i64 });
    }
    facts.set("arrow_count", world.arrows(id));
    if let Some((amount, _)) = kind.arms.promotion.as_ref().map(|p| (p.experience, 0)) {
        facts.set("rank_progress", object.fight.experience.to_f32() / amount.to_f32().max(1.0));
        facts.set("rank_experience", object.fight.experience.to_f32());
    }
    if !friend {
        return facts;
    }
    if let Some((good, amount)) = object.carrying {
        facts.set("carrying", &vdict! { "resource" => &text(RESOURCES[good.resource as usize]), "detail" => &text(world.kinds.words.text(good.detail)), "amount" => amount.to_f32() });
    }
    if let Some((resource, gain)) = &object.trade.goods {
        facts.set("goods", &vdict! { "resource" => &text(RESOURCES[*resource as usize]), "amount" => gain.trader });
    }
    facts.set("markets", &numbers(object.trade.markets.iter().copied()));
    facts.set("stance", &text(format!("{:?}", object.fight.stance)));
    facts.set("idle", object.orders.list.is_empty());
    facts.set("orders", object.orders.list.len() as i64);
    facts.set("fleeing", world.is_fleeing(id));
    facts.set("guards", object.fight.guards.map_or(0, i64::from));
    facts.set("guarded_by", &numbers(object.fight.guarded_by.iter().copied()));
    facts.set("former_work", !object.former_work.is_empty());
    facts.set("formation", &text(world.formation_of(id).unwrap_or("special/formations/null")));
    facts.set("patrols", kind.arms.behaviour.as_ref().is_some_and(|b| b.can_patrol));
    facts.set("can_guard", kind.arms.behaviour.as_ref().is_some_and(|b| b.can_guard));
    facts.set("has_stance", kind.arms.behaviour.is_some() && kind.motion.is_some());
    facts.set("garrisoned", &numbers(object.garrison.iter().copied()));
    facts.set("occupied", world.occupied(id).to_f32());
    facts.set("on_turrets", &numbers(object.turrets.iter().map(|t| t.unwrap_or(0))));
    facts.set("turret_of", object.turret.map_or(0, |t| i64::from(t.0)));
    if kind.arms.gate_range.is_some() {
        facts.set("gate", &vdict! { "open" => object.gate.open, "locked" => object.gate.locked });
    }
    if let Some(pack) = &kind.arms.pack {
        facts.set("pack", &vdict! { "packed" => pack.is_packed, "running" => object.rebuilding.is_some() });
    }
    if let Some(change) = &object.rebuilding {
        facts.set("rebuilding", &vdict! { "kind" => &text(&change.kind), "progress" => ((world.time - change.began) as f64 / (change.ends - change.began).max(1) as f64).min(1.0), "left" => seconds(change.ends.saturating_sub(world.time)) });
    }
    facts.set("can_stand_on_turrets", kind.turretable);
    facts.set("alarm", kind.arms.alarm.is_some());
    facts.set("shares", object.shares);
    facts.set("sharable", kind.dropsite.as_ref().is_some_and(|d| d.sharable));
    facts.set("market", kind.arms.market.is_some());
    facts.set("trader", kind.arms.trader.is_some());
    facts.set("rally", &list(object.production.rally.iter().map(|r| vdict! {
        "place" => Vector3::new(r.place.x.to_f32(), world.ground.height(r.place).max(world.ground.water()).to_f32(), -r.place.z.to_f32()),
        "target" => r.target.map_or(0, i64::from),
        "errand" => &text(format!("{:?}", r.errand).split(['(', ' ', '{']).next().unwrap_or("")),
    })));
    facts.set("repeats", object.production.repeats);
    facts.set("queue", &list(object.production.queue.iter().enumerate().map(|(i, b)| {
        let mut facts = batch(world, object, b);
        // Whatever has begun and does not stand in front any more waits for its turn, like everything in a building that is itself inside something.
        facts.set("paused", b.started && (i > 0 || object.inside.is_some()));
        facts
    })));
    if kind.arms.decay.is_some() && let Some(place) = world.place_in_world(id) {
        facts.set("cut_off", world.is_cut_off(place));
    }
    let offers = world.offers(id).into_iter().map(|offer| match offer {
        Offer::Done => PackedStringArray::new(),
        Offer::One(name) => texts([name]),
        Offer::Either(a, b) => texts([a, b]),
    });
    facts.set("research", &offers.collect::<Array<PackedStringArray>>());
    facts.set("trains", &texts(world.trains(id)));
    facts.set("builds", &texts(world.builds(id)));
    let player = owner;
    let upgrades: Vec<(usize, String)> = world.upgrades(id);
    let upgrades = upgrades.into_iter().filter_map(|(at, target)| {
        let upgrade = kind.arms.upgrades.get(at)?;
        let mut conditions = Array::new();
        requirement(world, player, &upgrade.requirement, &mut conditions);
        Some(vdict! { "kind" => &text(target), "icon" => &text(&upgrade.icon), "tooltip" => &text(&upgrade.tooltip), "cost" => &amounts(&upgrade.cost), "time" => upgrade.seconds.to_f32(), "requirements" => &conditions, "met" => world.fulfils(player, &upgrade.requirement) })
    });
    facts.set("upgrades", &list(upgrades.collect::<Vec<_>>()));
    facts
}

/// Which resource somebody gathers right now.
pub fn gathers(object: &sim::world::Object) -> Option<usize> {
    match object.orders.list.front().map(|o| &o.task) {
        Some(sim::work::Task::Gather { good, .. }) => Some(good.resource as usize),
        _ => None,
    }
}

pub fn player(world: &World, number: u8) -> Facts {
    let Some(player) = world.players.get(number as usize) else { return Facts::new() };
    let mut gatherers = [0i32; 4];
    for resource in world.objects.iter().flatten().filter(|o| o.owner == number).filter_map(gathers) {
        gatherers[resource] += 1;
    }
    let phase = ["phase_city", "phase_town", "phase_village"].iter().find(|p| player.researched.iter().any(|r| r == *p || r.starts_with(&format!("{p}_")))).copied().unwrap_or("phase_village");
    let state = match player.state {
        State::Active => "active",
        State::Won => "won",
        State::Defeated => "defeated",
    };
    let resources: PackedFloat32Array = player.resources.iter().map(|r| r.floor() as f32).collect();
    vdict! {
        "number" => i64::from(number),
        "name" => &text(&player.name),
        "civ" => &text(&player.civ),
        "colour" => Color::from_rgba8(player.color[0], player.color[1], player.color[2], 255),
        "state" => &text(state),
        "team" => player.team.map_or(-1, i64::from),
        "team_locked" => player.team_locked,
        "stances" => &player.stances.iter().map(|s| i32::from(*s)).collect::<PackedInt32Array>(),
        "resources" => &resources,
        "gatherers" => &gatherers.iter().copied().collect::<PackedInt32Array>(),
        "population" => player.population + player.reserved,
        "limit" => player.population_limit(),
        "most" => player.most_population,
        "training_blocked" => player.training_blocked,
        "phase" => &text(phase),
        "trading_goods" => &player.trading_goods.iter().map(|g| i32::from(*g)).collect::<PackedInt32Array>(),
        "is_computer" => player.is_computer,
        "kills" => i64::from(player.statistics.killed.total),
        "losses" => i64::from(player.statistics.lost_units.total),
        "controls_all" => player.controls_all,
        "shares_sight" => player.researched.contains("unlock_shared_los"),
        "researched" => &texts(&player.researched),
        "running" => &texts(&player.in_progress),
        "can_barter" => world.can_barter(number),
        "explored" => i64::from(world.sight.share_explored(&[number])),
        "land" => i64::from(world.territories.share(number)),
    }
}

/// Numbers of all players over time for the summary after a match, as JSON text.
pub fn summary(world: &World) -> String {
    let players = (0..world.players.len() as u8).map(|p| {
        let mut entries = world.players[p as usize].history.clone();
        entries.push(world.entry(p));
        entries
    });
    serde_json::to_string(&players.collect::<Vec<_>>()).unwrap_or_default()
}
