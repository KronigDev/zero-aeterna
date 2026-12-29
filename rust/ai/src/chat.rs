//! What computer opponents say. The texts are the English ones of the game, which are also the keys for their translations.
use crate::computer::Computer;
use serde::{Deserialize, Serialize};

/// Who is meant to read a message.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Audience {
    All,
    Allies,
    Player(u8),
}

/// What a placeholder like `%(_player_)s` stands for.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Parameter {
    Player(u8),
    /// Food, wood, stone or metal, written as inside a sentence.
    Resource(u8),
    Number(i32),
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Message {
    pub to: Audience,
    pub text: &'static str,
    /// Names of the placeholders and what belongs there.
    pub parameters: Vec<(&'static str, Parameter)>,
}

/// How a request to attack somebody is answered.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum AttackAnswer {
    Join,
    Decline,
    /// First this player will be attacked.
    Other(u8),
}

/// How a request to become allies or neutral is answered.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Answer {
    Decline,
    DeclineSuggestNeutral,
    DeclineRepeatedOffer,
    Accept,
    AcceptWithTribute,
    WaitingForTribute,
}

/// An amount of a resource.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Price {
    pub resource: usize,
    pub amount: f64,
}

const HUGE_ATTACK: [&str; 3] = [
    "I am starting a massive military campaign against %(_player_)s, come and join me.",
    "I have set up a huge army to crush %(_player_)s. Join me and you will have your share of the loot.",
    "I am launching an unprecedented attack against %(_player_)s. Bring your armies and we may soon win this war.",
];
const ATTACK: [&str; 3] = [
    "I am launching an attack against %(_player_)s.",
    "I have just sent an army against %(_player_)s.",
    "I am sending an army against %(_player_)s.",
];
const ATTACK_REQUESTED: &str = "Attack against %(_player_)s requested.";

const JOIN_ATTACK: [&str; 2] = [
    "Let me regroup my army and I will then join you against %(_player_)s.",
    "I am finishing preparations to attack %(_player_)s.",
];
const DECLINE_ATTACK: [&str; 2] = [
    "Sorry, I do not have enough soldiers currently; but my next attack will target %(_player_)s.",
    "Sorry, I still need to strengthen my army. However, I will attack %(_player_)s next.",
];
const OTHER_ATTACK: &str = "I cannot help you against %(_player_)s for the time being, I am planning to attack %(_player_2)s first.";

const SENT_TRIBUTE: [&str; 3] = [
    "Here is a gift for you, %(_player_)s. Make good use of it.",
    "I see you are in a bad situation, %(_player_)s. I hope this helps.",
    "I can help you this time, %(_player_)s, but you should manage your resources more carefully in the future.",
];
const REQUEST_TRIBUTE: [&str; 3] = [
    "I am in need of %(resource)s, can you help? I will make it up to you.",
    "I would participate more efficiently in our common war effort if you could provide me some %(resource)s.",
    "If you can spare me some %(resource)s, I will be able to strengthen my army.",
];

const TRADE_ROUTE: [&str; 2] = [
    "I have set up a new route with %(_player_)s. Trading will be profitable for all of us.",
    "A new trade route is set up with %(_player_)s. Take your share of the profits.",
];

const NOW_ALLIES: &str = "%(_player_)s and I are now allies.";
const NOW_NEUTRAL: &str = "%(_player_)s and I are now neutral.";
const NOW_ENEMIES: &str = "%(_player_)s and I are now enemies.";

const EMERGENCY: [&str; 3] = [
    "My armies failed while defending my empire. Please honor our alliance and send help!",
    "My humble armies feel weak and tired. My civilization depends on our alliance, please send help!",
    "I need your help. Please do not let my armies fall!",
];
const EMERGENCY_OVER: [&str; 2] = [
    "My empire regained its old strength, now it is time to seek revenge together!",
    "My civilization raised from the ashes. Now my armies feel stronger and eager to fight for our alliance.",
];

/// Answers to somebody who wants to become an ally.
fn answers_to_alliance(answer: Answer) -> &'static [&'static str] {
    match answer {
        Answer::Decline => &[
            "I cannot accept your offer to become allies, %(_player_)s.",
            "I must decline your offer of alliance, %(_player_)s.",
            "An alliance with you is not in my best interest, %(_player_)s.",
        ],
        Answer::DeclineSuggestNeutral => &[
            "I will not be your ally, %(_player_)s. However, I will consider a neutrality pact.",
            "I reject your request for alliance, %(_player_)s, but we could become neutral.",
            "%(_player_)s, only a neutrality agreement is conceivable to me.",
        ],
        Answer::DeclineRepeatedOffer => &[
            "Our previous alliance did not work out, %(_player_)s. I must decline your offer.",
            "I won’t ally you again, %(_player_)s!",
            "No more alliances between us, %(_player_)s!",
            "Your request for peace means nothing to me anymore, %(_player_)s!",
            "My answer to your repeated peace proposal will remain war, %(_player_)s!",
        ],
        Answer::Accept => &[
            "I will accept your offer to become allies, %(_player_)s. We will both benefit from this partnership.",
            "An alliance between us is a good idea, %(_player_)s.",
            "Let both of our people prosper from a peaceful association, %(_player_)s.",
            "We have found common ground, %(_player_)s. I accept the alliance.",
            "%(_player_)s, consider us allies from now on.",
        ],
        Answer::AcceptWithTribute => &[
            "I will ally with you, %(_player_)s, but only if you send me a tribute of %(_amount_)s %(_resource_)s.",
            "%(_player_)s, you must send me a tribute of %(_amount_)s %(_resource_)s before I accept an alliance with you.",
            "Unless you send me %(_amount_)s %(_resource_)s, an alliance won’t be formed, %(_player_)s.",
        ],
        Answer::WaitingForTribute => &[
            "%(_player_)s, my offer still stands. I will ally with you only if you send me a tribute of %(_amount_)s %(_resource_)s.",
            "I’m still waiting for %(_amount_)s %(_resource_)s before accepting your alliance, %(_player_)s.",
            "%(_player_)s, if you do not send me part of the %(_amount_)s %(_resource_)s tribute soon, I will break off our negotiations.",
        ],
    }
}

/// Answers to somebody who wants to become neutral.
fn answers_to_peace(answer: Answer) -> &'static [&'static str] {
    match answer {
        Answer::Decline | Answer::DeclineSuggestNeutral => &[
            "I will not become neutral with you, %(_player_)s.",
            "%(_player_)s, I must decline your request for a neutrality pact.",
        ],
        Answer::DeclineRepeatedOffer => &["Our previous neutrality agreement ended in failure, %(_player_)s; I will not consider another one."],
        Answer::Accept => &[
            "I welcome your request for peace between our civilizations, %(_player_)s. I will accept.",
            "%(_player_)s, I will accept your neutrality request. May both our civilizations benefit.",
        ],
        Answer::AcceptWithTribute => &[
            "If you send me a tribute of %(_amount_)s %(_resource_)s, I will accept your neutrality request, %(_player_)s.",
            "%(_player_)s, if you send me %(_amount_)s %(_resource_)s, I will accept a neutrality pact.",
        ],
        Answer::WaitingForTribute => &[
            "%(_player_)s, I will not accept your neutrality request unless you tribute me %(_amount_)s %(_resource_)s soon.",
            "%(_player_)s, if you do not send me part of the %(_amount_)s %(_resource_)s tribute soon, I will break off our negotiations.",
        ],
    }
}

const OFFER_ALLIANCE: [&str; 1] = ["%(_player_)s, it would help both of our civilizations if we formed an alliance. If you become allies with me, I will respond in kind."];
const OFFER_PEACE: [&str; 2] = [
    "%(_player_)s, I would like to request a neutrality pact between our civilizations. If you become neutral with me, I will respond in kind.",
    "%(_player_)s, it would be both to our benefit if we negotiated a neutrality pact. I will become neutral with you if you do the same.",
];
const ALLIANCE_EXPIRED: [&str; 2] = [
    "%(_player_)s, my offer for an alliance has expired.",
    "%(_player_)s, I have rescinded my previous offer for an alliance between us.",
];
const PEACE_EXPIRED: [&str; 2] = [
    "%(_player_)s, I have decided to revoke my offer for a neutrality pact.",
    "%(_player_)s, as you have failed to respond to my request for peace between us, I have abrogated my offer.",
];

impl Computer {
    fn say(&mut self, to: Audience, texts: &[&'static str], parameters: Vec<(&'static str, Parameter)>) {
        if let Some(text) = self.dice.pick(texts) {
            self.messages.push(Message { to, text, parameters });
        }
    }

    fn say_about(&mut self, to: Audience, texts: &[&'static str], player: u8) {
        self.say(to, texts, vec![("_player_", Parameter::Player(player))]);
    }

    pub fn announce_attack(&mut self, enemy: u8, is_huge: bool) {
        self.say_about(Audience::Allies, if is_huge { &HUGE_ATTACK } else { &ATTACK }, enemy);
    }

    pub fn announce_attack_request(&mut self, enemy: u8) {
        self.say_about(Audience::Allies, &[ATTACK_REQUESTED], enemy);
    }

    pub fn answer_attack_request(&mut self, enemy: u8, answer: AttackAnswer) {
        match answer {
            AttackAnswer::Join => self.say_about(Audience::Allies, &JOIN_ATTACK, enemy),
            AttackAnswer::Decline => self.say_about(Audience::Allies, &DECLINE_ATTACK, enemy),
            AttackAnswer::Other(other) => self.say(Audience::Allies, &[OTHER_ATTACK], vec![("_player_", Parameter::Player(enemy)), ("_player_2", Parameter::Player(other))]),
        }
    }

    pub fn announce_tribute(&mut self, player: u8) {
        self.say_about(Audience::Allies, &SENT_TRIBUTE, player);
    }

    pub fn ask_for_tribute(&mut self, resource: usize) {
        self.say(Audience::Allies, &REQUEST_TRIBUTE, vec![("resource", Parameter::Resource(resource as u8))]);
    }

    pub fn announce_trade_route(&mut self, player: u8) {
        self.say_about(Audience::Allies, &TRADE_ROUTE, player);
    }

    pub fn announce_diplomacy(&mut self, player: u8, stance: i8) {
        let text = match stance {
            1 => NOW_ALLIES,
            0 => NOW_NEUTRAL,
            _ => NOW_ENEMIES,
        };
        self.say_about(Audience::All, &[text], player);
    }

    pub fn announce_emergency(&mut self, begins: bool) {
        self.say(Audience::Allies, if begins { &EMERGENCY } else { &EMERGENCY_OVER }, Vec::new());
    }

    /// Answer to somebody who wants to become an ally or neutral.
    pub fn answer_diplomacy(&mut self, player: u8, stance: i8, answer: Answer, price: Option<Price>) {
        let texts = if stance > 0 { answers_to_alliance(answer) } else { answers_to_peace(answer) };
        let mut parameters = vec![("_player_", Parameter::Player(player))];
        if let Some(price) = price {
            parameters.extend([("_amount_", Parameter::Number(price.amount as i32)), ("_resource_", Parameter::Resource(price.resource as u8))]);
        }
        self.say(Audience::Player(player), texts, parameters);
    }

    pub fn offer_diplomacy(&mut self, player: u8, stance: i8) {
        self.say_about(Audience::Player(player), if stance > 0 { &OFFER_ALLIANCE } else { &OFFER_PEACE }, player);
    }

    pub fn revoke_offer(&mut self, player: u8, stance: i8) {
        self.say_about(Audience::Player(player), if stance > 0 { &ALLIANCE_EXPIRED } else { &PEACE_EXPIRED }, player);
    }
}
