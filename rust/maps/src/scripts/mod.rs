//! One script for every random map.
use crate::map::RandomMap;

/// What the scripts use.
mod common {
    pub use crate::area::Area;
    pub use crate::base::*;
    pub use crate::biome::Biome;
    pub use crate::class::TileClass;
    pub use crate::constraint::*;
    pub use crate::gaia::*;
    pub use crate::group::*;
    pub use crate::landscape::*;
    pub use crate::map::{Heights, Object, RandomMap, SEA_LEVEL};
    pub use crate::noise::Noise;
    pub use crate::painter::*;
    pub use crate::placer::*;
    pub use crate::players::{Placement, Stronghold};
    pub use crate::terrain::*;
    pub use crate::vector::*;
    pub use crate::{avoid, mix, stay, terrains};
    pub use std::f64::consts::PI;
}

type Script = fn(&RandomMap);

macro_rules! scripts {
    ($($name:ident)*) => {
        $(mod $name;)*
        /// Every script by the name of its map.
        pub const SCRIPTS: &[(&str, Script)] = &[$((stringify!($name), $name::generate)),*];
    };
}

scripts! {
    aegean_sea
    african_plains
    alpine_lakes
    alpine_passes
    alpine_valley
    ambush
    anatolian_plateau
    archipelago
    arctic_summer
    ardennes_forest
    atlas_mountains
    bahrain
    belgian_uplands
    botswanan_haven
    caledonian_meadows
    cantabrian_highlands
    canyon
    coast_range
    continent
    corinthian_isthmus
    corsica
    cycladic_archipelago
    danubius
    deep_forest
    dodecanese
    elephantine
    empire
    english_channel
    extinct_volcano
    fair_mainland
    fields_of_meroe
    flood
    foothills
    fortress
    frontier
    gear
    guadalquivir_river
    gulf_of_bothnia
    harbor
    hellas
    hells_pass
    hyrcanian_shores
    india
    island_stronghold
    islands
    jebel_barkal
    kerala
    lake
    land_grab
    latium
    lions_den
    lorraine_plain
    lower_nubia
    mainland
    marmara
    mediterranean
    migration
    neareastern_badlands
    new_rms_test
    ngorongoro
    northern_lights
    oasis
    persian_highlands
    phoenician_levant
    polar_sea
    pompeii
    pyrenean_sierra
    ratumacos
    red_sea
    rhine_marshlands
    river_archipelago
    rivers
    saharan_oases
    sahel
    sahel_watering_holes
    schwarzwald
    scythian_rivulet
    snowflake_searocks
    stronghold
    survivalofthefittest
    syria
    the_nile
    unknown
    volcanic_lands
    wall_demo
    wild_lake
}
