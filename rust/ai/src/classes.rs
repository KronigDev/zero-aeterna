//! Classes of objects that the computer opponents care about.
use sim::kind::{Kind, Word, Words};

macro_rules! classes {
    ($($name:ident),* $(,)?) => {
        #[derive(Clone, Copy, Debug, PartialEq, Eq)]
        pub enum Class { $($name),* }

        const NAMES: &[&str] = &[$(stringify!($name)),*];
    };
}

classes!(
    Animal, ArmyCamp, Arsenal, Barracks, BoltShooter, Champion, CitizenSoldier, CivCentre, Civic, Civilian, Colony, ConquestCritical, Corral, Dock,
    Domestic, DropsiteFood, DropsiteWood, Elephant, ElephantStable, Farmstead, FastMoving, Field, FishingBoat, Forge, Fortress, GarrisonFortress,
    Gate, Healer, Hero, House, Infantry, Market, Melee, Military, Naval, Palisade, Range, Ranged, Relic, RotaryMill, SeaCreature, Ship, Shipyard,
    Siege, SiegeTower, Soldier, Stable, StoneThrower, StoneTower, Storehouse, Structure, Support, Temple, Tower, Town, Trade, Trader, Unit, Village,
    Wall, WallTower, Wonder, Worker,
);

impl Class {
    pub fn name(self) -> &'static str {
        NAMES[self as usize]
    }
}

/// The numbers of all these classes in a match. A class without a number does not occur in it.
#[derive(Default)]
pub struct Numbers {
    words: Vec<Option<Word>>,
    known: usize,
}

impl Numbers {
    /// Look up classes that may have appeared since the last time.
    pub fn update(&mut self, words: &Words) {
        if self.known != words.count() {
            self.known = words.count();
            self.words = NAMES.iter().map(|name| words.find(name)).collect();
        }
    }

    pub fn is(&self, kind: &Kind, class: Class) -> bool {
        self.words[class as usize].is_some_and(|word| kind.is(word))
    }
}
