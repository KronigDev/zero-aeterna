//! Connects the simulation to Godot.
use godot::init::InitStage;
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
unsafe impl ExtensionLibrary for Bridge {
    fn on_stage_init(stage: InitStage) {
        if stage == InitStage::Scene {
            stay();
        }
    }
}

/// Godot unloads this library when the game ends. A thread that still prepares a match at that moment would lose the code that it
/// is running, and the game would crash. So the library stays until the system ends the threads together with the program.
fn stay() {
    #[cfg(windows)]
    {
        const PIN: u32 = 1;
        const FROM_ADDRESS: u32 = 4;
        unsafe extern "system" {
            fn GetModuleHandleExW(flags: u32, address: *const std::ffi::c_void, module: *mut *mut std::ffi::c_void) -> i32;
        }
        let mut module = std::ptr::null_mut();
        // SAFETY: the address of a function in this library is a valid way to name it, and `module` can be written to.
        unsafe { GetModuleHandleExW(PIN | FROM_ADDRESS, stay as *const std::ffi::c_void, &raw mut module) };
    }
}
