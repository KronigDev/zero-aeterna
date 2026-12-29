//! The computer opponents of a match. They read the world and answer with commands, just like people. This is a native
//! version of Petra, the computer opponent of 0 A.D.
//!
//! `Computers` is all that the rest of the program needs. Every opponent is a `Computer`, whose parts are spread over
//! the modules: `headquarters` decides what to do next, `queues` divides the resources, `bases` and `worker` keep the
//! people busy, `attacks` and `defense` lead the soldiers.
mod army;
mod attack;
mod attacks;
mod base;
mod bases;
mod builders;
pub mod chat;
mod classes;
mod common;
mod computer;
mod computers;
mod config;
mod defense;
mod dice;
mod diplomacy;
mod emergency;
mod expansion;
mod facts;
mod fights;
mod game;
mod garrisons;
mod headquarters;
mod influence;
mod journeys;
mod land;
mod making;
mod naval;
mod notes;
mod orders;
mod place;
mod placing;
mod plans;
mod queues;
mod regions;
mod research;
mod start;
mod targets;
#[cfg(test)]
mod tests;
mod trade;
mod victory;
mod worker;

pub use computers::{Computers, computer_players};
