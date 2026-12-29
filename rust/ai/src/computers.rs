//! All computer opponents of a match and how the rest of the program talks to them.
use crate::chat::Message;
use crate::common::{Common, News, Request};
use crate::computer::Computer;
use crate::config::Difficulty;
use rayon::prelude::*;
use serde::{Deserialize, Serialize};
use sim::commands::Command;
use sim::random::Random;
use sim::setup::Settings;
use sim::world::World;

/// What somebody expects who asks for a tribute without naming an amount.
const USUAL_TRIBUTE: f64 = 100.0;

/// All computer players of a match.
#[derive(Serialize, Deserialize)]
pub struct Computers {
    common: Common,
    players: Vec<Computer>,
}

/// Number, difficulty from 0 to 5 and behaviour of all players that the computer controls.
pub fn computer_players(settings: &Settings) -> Vec<(u8, i32, String)> {
    let players = settings.player_data.iter().enumerate().filter_map(|(number, player)| Some((number as u8, player.as_ref()?)));
    let computers = players.filter(|(number, player)| *number > 0 && player.computer.as_ref().is_some_and(|name| !name.is_empty()));
    computers.map(|(number, player)| (number, player.difficulty.unwrap_or(3), player.behaviour.clone().unwrap_or_else(|| "random".to_owned()))).collect()
}

impl Computers {
    /// The behaviour is one of random, balanced, aggressive and defensive.
    pub fn new(world: &World, players: &[(u8, i32, String)], seed: u64) -> Self {
        let mut common = Common::default();
        common.look_around(world);
        let mut random = Random::new(seed);
        let players: Vec<_> = players.iter().map(|player| (player, random.next())).collect();
        let players = players.into_par_iter().map(|((me, difficulty, behaviour), seed)| Computer::new(world, &common, *me, Difficulty::new(*difficulty), behaviour, seed)).collect();
        Self { common, players }
    }

    /// Called once per turn (200 ms) after the world has stepped, with the events of that turn still in `world.events`.
    /// Returns what they order.
    pub fn think(&mut self, world: &World) -> Vec<(u8, Command)> {
        self.common.update(world);
        let common = &self.common;
        self.players.par_iter_mut().for_each(|player| player.think(world, common));
        let mut orders = Vec::new();
        for player in &mut self.players {
            orders.extend(player.orders.drain(..).map(|order| (player.me, order)));
            self.common.news.extend(player.requests.drain(..).map(|request| News::Asked { from: player.me, request }));
        }
        self.common.forget_before(self.players.iter().map(|p| p.heard).min().unwrap_or(u64::MAX));
        orders
    }

    /// Everything they have in mind, for saved games.
    pub fn save(&self) -> Vec<u8> {
        postcard::to_stdvec(self).expect("everything can be written down")
    }

    /// Go on exactly where `save` was called.
    pub fn restore(&mut self, bytes: &[u8]) -> Result<(), String> {
        *self = postcard::from_bytes(bytes).map_err(|error| error.to_string())?;
        Ok(())
    }

    /// What the players are saving for and which attacks they plan, to find out why somebody does not get on.
    pub fn explain(&self) -> String {
        self.players.iter().map(Computer::explain).collect()
    }

    /// What they have said since the last time, together with who says it.
    pub fn take_messages(&mut self) -> Vec<(u8, Message)> {
        self.players.iter_mut().flat_map(|player| player.messages.drain(..).map(|message| (player.me, message)).collect::<Vec<_>>()).collect()
    }

    /// Tell them what another player asks for. Commands that are no requests have no effect here.
    pub fn hear(&mut self, from: u8, command: &Command) {
        let request = match *command {
            Command::AskAttack(against) => Request::Attack { against },
            Command::AskTribute { from: of, resource } if resource < 4 => Request::Tribute { of, resource: resource.into(), amount: USUAL_TRIBUTE },
            Command::AskDiplomacy { to, stance } => Request::Diplomacy { to, stance },
            _ => return,
        };
        self.common.news.push_back(News::Asked { from, request });
    }
}
