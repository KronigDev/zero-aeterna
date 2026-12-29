//! Connects the simulation to Godot.
use godot::prelude::*;

mod borders;
mod charts;
mod cover;
mod facts;
mod figures;
mod game;
mod inspect;
mod library;
mod painter;
mod preparation;
mod recording;
mod runner;
mod stage;
mod workshop;
mod world_map;

struct Bridge;

#[gdextension]
unsafe impl ExtensionLibrary for Bridge {}
