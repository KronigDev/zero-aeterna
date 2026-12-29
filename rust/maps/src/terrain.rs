//! Names and what the ground can be covered with.
use std::collections::BTreeSet;
use std::sync::Mutex;

/// Name of a template or texture. The few hundred different ones are kept until the program ends, so that scripts can pass them around freely.
pub type Name = &'static str;

pub fn name(text: &str) -> Name {
    static NAMES: Mutex<BTreeSet<Name>> = Mutex::new(BTreeSet::new());
    let mut names = NAMES.lock().expect("nothing here can panic");
    names.get(text).copied().unwrap_or_else(|| {
        let kept: Name = Box::leak(text.into());
        names.insert(kept);
        kept
    })
}

/// Something to look at that has no part in the game.
pub fn actor(path: &str) -> Name {
    name(&format!("actor|{path}.xml"))
}

/// Covers a tile with a texture and possibly a tree or the like.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Terrain {
    Bare(Name),
    /// Texture and what stands on it.
    Grown(Name, Name),
    /// Any of these, chosen anew for every tile.
    Mixed(&'static [Terrain]),
}

impl Terrain {
    /// Names of all grounds that can be chosen.
    pub fn textures(self) -> Vec<Name> {
        match self {
            Self::Bare(texture) | Self::Grown(texture, _) => vec![texture],
            Self::Mixed(choices) => choices.iter().flat_map(|terrain| terrain.textures()).collect(),
        }
    }

    /// The first of a mixture, everything else is itself.
    pub fn first(self) -> Self {
        if let Self::Mixed(choices) = self {
            choices[0].first()
        } else {
            self
        }
    }

    /// Like names, the different mixtures are kept.
    pub fn mixed(choices: Vec<Terrain>) -> Self {
        static MIXTURES: Mutex<BTreeSet<&'static [Terrain]>> = Mutex::new(BTreeSet::new());
        assert!(!choices.is_empty(), "a mixture needs something to choose from");
        let mut mixtures = MIXTURES.lock().expect("nothing here can panic");
        Self::Mixed(mixtures.get(choices.as_slice()).copied().unwrap_or_else(|| {
            let kept: &'static [Terrain] = choices.leak();
            mixtures.insert(kept);
            kept
        }))
    }
}

/// A texture with a tree or anything else on every tile.
pub fn grown(ground: impl Into<Terrain>, template: Name) -> Terrain {
    match ground.into() {
        Terrain::Bare(texture) | Terrain::Grown(texture, _) => Terrain::Grown(texture, template),
        Terrain::Mixed(choices) => Terrain::mixed(choices.iter().map(|choice| grown(*choice, template)).collect()),
    }
}

impl From<Name> for Terrain {
    fn from(texture: Name) -> Self {
        Self::Bare(texture)
    }
}

impl<T: Into<Terrain>, const N: usize> From<[T; N]> for Terrain {
    fn from(choices: [T; N]) -> Self {
        Self::mixed(choices.into_iter().map(Into::into).collect())
    }
}

/// A list of terrains made of names, terrains and lists of these.
#[macro_export]
macro_rules! terrains {
    ($($terrain:expr),* $(,)?) => {
        [$($crate::terrain::Terrain::from($terrain)),*]
    };
}

/// Any of the given terrains, chosen anew for every tile.
#[macro_export]
macro_rules! mix {
    ($($terrain:expr),* $(,)?) => {
        $crate::terrain::Terrain::from($crate::terrains![$($terrain),*])
    };
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn keeps_every_name_and_mixture_once() {
        assert!(std::ptr::eq(name("grass"), name(&String::from("grass"))));
        let forest = || mix!["floor", ["floor", "grass"], grown("floor", "oak")];
        let (Terrain::Mixed(a), Terrain::Mixed(b)) = (forest(), forest()) else {
            panic!("not a mixture")
        };
        assert!(std::ptr::eq(a, b) && a.len() == 3);
    }
}
