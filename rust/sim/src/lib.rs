//! Deterministic game simulation. Knows nothing about rendering, sound or input devices.
//!
//! All state uses fixed-point numbers, and every parallel step reads the old state and writes the new one.
//! The result is therefore identical on every machine and for every number of threads, which multiplayer
//! and replays depend on.

pub mod arms;
pub mod auras;
pub mod behaviour;
pub mod bits;
pub mod changes;
pub mod combat;
pub mod commands;
pub mod fixed;
pub mod formation;
pub mod gates;
pub mod ground;
pub mod holders;
pub mod kind;
pub mod kinds;
pub mod motion;
pub mod obstacles;
pub mod path;
pub mod placement;
pub mod players;
pub mod random;
pub mod research;
pub mod rules;
pub mod save;
pub mod scripts;
pub mod setup;
pub mod sight;
pub mod statistics;
pub mod territory;
pub mod town;
pub mod trade;
pub mod work;
pub mod world;

/// Length of one simulation turn in milliseconds, the same as in the original game.
pub const TURN_MS: u32 = 200;
