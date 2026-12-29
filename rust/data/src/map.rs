//! Maps: the shape and texture of the ground, the environment and all objects at the start of a match.
use crate::decimal;
use crate::node::Node;
use crate::templates::Error;
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;

/// Side length of a ground tile in game units.
pub const TILE: i32 = 4;
/// Stored height steps per game unit.
pub const HEIGHT_STEPS: i32 = 92;
const PATCH: usize = 16;
/// Beginning of every map in the short form; changes whenever the form does.
const MARK: u32 = 0x5a41_0002;

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Map {
    /// Tiles per side; there is one more height than tiles in every row.
    pub size: usize,
    pub heights: Vec<u16>,
    pub textures: Vec<String>,
    /// Index into `textures` per tile, row by row.
    pub tiles: Vec<u16>,
    /// Higher values lie on top where two textures meet.
    pub priorities: Vec<u32>,
    pub environment: Node,
    pub camera: Node,
    /// Match settings as JSON text.
    pub settings: String,
    pub objects: Vec<Object>,
    pub flights: Vec<Flight>,
}

/// A way for the camera, shown in scenes between the action.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Flight {
    pub name: String,
    pub speed: f32,
    /// `ease_in`, `ease_out`, `ease_inout`, `ease_outin` or anything else for an even pace.
    pub mode: String,
    pub style: String,
    pub points: Vec<FlightPoint>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct FlightPoint {
    /// Seconds since the point before.
    pub wait: f32,
    pub place: Option<[f32; 3]>,
    /// What the camera looks at.
    pub target: Option<[f32; 3]>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Object {
    pub id: u32,
    pub template: String,
    pub player: u8,
    /// Position and angle as 16.16 fixed-point numbers.
    pub x: i32,
    pub z: i32,
    pub angle: i32,
    /// Numbers of the objects inside.
    pub garrison: Vec<u32>,
    /// Pieces of the same wall share these numbers and may overlap.
    pub groups: [u32; 2],
}

struct Reader<'a>(&'a [u8]);

impl<'a> Reader<'a> {
    fn bytes(&mut self, count: usize) -> Result<&'a [u8], Error> {
        let (head, tail) = self.0.split_at_checked(count).ok_or_else(|| Error("the file ends too early".into()))?;
        self.0 = tail;
        Ok(head)
    }

    fn number(&mut self) -> Result<u32, Error> {
        Ok(u32::from_le_bytes(self.bytes(4)?.try_into().expect("four bytes")))
    }
}

impl Map {
    /// Load `<path>.map` (everything in one, see `write`), or `<path>.pmp` (ground) and `<path>.xml` (everything else).
    pub fn load(path: &Path) -> Result<Self, Error> {
        let named = |file: &Path, e: String| Error(format!("{}: {e}", file.display()));
        // Names of maps may contain dots.
        let with = |ending: &str| {
            let mut name = path.as_os_str().to_owned();
            name.push(ending);
            std::path::PathBuf::from(name)
        };
        let whole = with(".map");
        if whole.exists() {
            return Self::from_bytes(&fs::read(&whole).map_err(|e| named(&whole, e.to_string()))?).map_err(|e| named(&whole, e.0));
        }
        let (ground, scenario) = (with(".pmp"), with(".xml"));
        let text = fs::read_to_string(&scenario).map_err(|e| named(&scenario, e.to_string()))?;
        // Maps without a file for the ground are flat and look the same everywhere.
        let mut map = if ground.exists() { Self::ground(&fs::read(&ground).map_err(|e| named(&ground, e.to_string()))?).map_err(|e| named(&ground, e.0))? } else { Self::flat(9 * PATCH, "grass1_spring", 0, 16384) };
        map.scenario(&text, !ground.exists()).map_err(|e| named(&scenario, e.0))?;
        Ok(map)
    }

    /// Everything in a short form, for maps from the editor, random maps in stored matches and for sending them to others.
    pub fn to_bytes(&self) -> Vec<u8> {
        postcard::to_stdvec(&(MARK, self)).expect("everything can be written down")
    }

    pub fn from_bytes(bytes: &[u8]) -> Result<Self, Error> {
        let (mark, map): (u32, Self) = postcard::from_bytes(bytes).map_err(|e| Error(e.to_string()))?;
        let (tiles, points) = (map.size.saturating_mul(map.size), (map.size + 1).saturating_mul(map.size + 1));
        // These bytes may come from somebody else, so nothing may point to where there is nothing.
        let sound = mark == MARK && (1..=1024).contains(&map.size) && map.heights.len() == points && map.tiles.len() == tiles && map.priorities.len() == tiles && map.tiles.iter().all(|t| usize::from(*t) < map.textures.len());
        if sound { Ok(map) } else { Err(Error("not a map of this version".into())) }
    }

    fn ground(file: &[u8]) -> Result<Self, Error> {
        let mut r = Reader(file);
        if r.bytes(4)? != b"PSMP" || r.number()? != 7 {
            return Err(Error("not a map of version 7".into()));
        }
        r.number()?; // length of the data
        let patches = r.number()? as usize;
        if patches == 0 || patches > 64 {
            return Err(Error(format!("impossible size: {patches} patches")));
        }
        let size = patches * PATCH;
        let heights = r.bytes((size + 1) * (size + 1) * 2)?.as_chunks::<2>().0.iter().map(|b| u16::from_le_bytes([b[0], b[1]])).collect();
        let textures: Vec<String> = (0..r.number()?)
            .map(|_| {
                let length = r.number()? as usize;
                Ok(String::from_utf8_lossy(r.bytes(length)?).into_owned())
            })
            .collect::<Result<_, Error>>()?;
        let (mut tiles, mut priorities) = (vec![0; size * size], vec![0; size * size]);
        // Tiles are stored patch by patch.
        for i in 0..size * size {
            let (patch, inside) = (i / (PATCH * PATCH), i % (PATCH * PATCH));
            let at = (patch / patches * PATCH + inside / PATCH) * size + patch % patches * PATCH + inside % PATCH;
            let tile = r.bytes(8)?;
            tiles[at] = u16::from_le_bytes([tile[0], tile[1]]);
            priorities[at] = u32::from_le_bytes([tile[4], tile[5], tile[6], tile[7]]);
            if usize::from(tiles[at]) >= textures.len() {
                return Err(Error(format!("tile {at} has an unknown texture")));
            }
        }
        Ok(Self { size, heights, textures, tiles, priorities, environment: Node::default(), camera: Node::default(), settings: String::new(), objects: Vec::new(), flights: Vec::new() })
    }

    fn flat(size: usize, texture: &str, priority: u32, height: u16) -> Self {
        Self {
            size,
            heights: vec![height; (size + 1) * (size + 1)],
            textures: vec![texture.to_owned()],
            tiles: vec![0; size * size],
            priorities: vec![priority; size * size],
            environment: Node::default(),
            camera: Node::default(),
            settings: String::new(),
            objects: Vec::new(),
            flights: Vec::new(),
        }
    }

    fn scenario(&mut self, text: &str, flat: bool) -> Result<(), Error> {
        let xml = roxmltree::Document::parse(text.trim_start_matches('\u{feff}')).map_err(|e| Error(e.to_string()))?;
        for part in xml.root_element().children().filter(|n| n.is_element()) {
            let mut tree = Node::default();
            match part.tag_name().name() {
                "Environment" => {
                    tree.apply(part, &mut Vec::new());
                    self.environment = tree.children.remove("Environment").unwrap_or_default();
                }
                "Camera" => {
                    tree.apply(part, &mut Vec::new());
                    self.camera = tree.children.remove("Camera").unwrap_or_default();
                }
                "Terrain" if flat => {
                    let number = |name: &str, usual: usize| part.attribute(name).and_then(|v| v.parse().ok()).unwrap_or(usual);
                    *self = Self::flat(number("patches", 9).clamp(1, 64) * PATCH, part.attribute("texture").unwrap_or("grass1_spring"), number("priority", 0) as u32, number("height", 16384) as u16);
                }
                "Paths" => self.flights = part.children().filter(|n| n.has_tag_name("Path")).map(flight).collect(),
                "ScriptSettings" => self.settings = part.text().unwrap_or("").trim().to_owned(),
                "Entities" => {
                    for entity in part.children().filter(|n| n.is_element()) {
                        self.objects.push(object(entity)?);
                    }
                }
                _ => {}
            }
        }
        Ok(())
    }

    /// Height of a grid point in game units.
    pub fn height(&self, x: usize, z: usize) -> f32 {
        f32::from(self.heights[z.min(self.size) * (self.size + 1) + x.min(self.size)]) / HEIGHT_STEPS as f32
    }

    /// Interpolated height at a position in game units.
    pub fn height_at(&self, x: f32, z: f32) -> f32 {
        let place = |v: f32| {
            let v = (v / TILE as f32).clamp(0.0, self.size as f32 - 0.001);
            (v as usize, v.fract())
        };
        let ((x, fx), (z, fz)) = (place(x), place(z));
        let row = |z| self.height(x, z) * (1.0 - fx) + self.height(x + 1, z) * fx;
        row(z) * (1.0 - fz) + row(z + 1) * fz
    }
}

/// A way for the camera.
fn flight(xml: roxmltree::Node) -> Flight {
    let text = |name: &str| xml.attribute(name).unwrap_or("").to_owned();
    let number = |node: roxmltree::Node, name: &str| node.attribute(name).and_then(|v| v.parse::<f32>().ok()).unwrap_or(0.0);
    let place = |node: roxmltree::Node, name: &str| node.children().find(|n| n.has_tag_name(name)).map(|n| ["x", "y", "z"].map(|axis| number(n, axis)));
    let points = xml.children().filter(|n| n.has_tag_name("Node")).map(|n| FlightPoint { wait: number(n, "deltatime"), place: place(n, "Position"), target: place(n, "Target") }).collect();
    Flight { name: text("name"), speed: xml.attribute("timescale").and_then(|v| v.parse().ok()).unwrap_or(1.0), mode: text("mode"), style: text("style"), points }
}

fn object(xml: roxmltree::Node) -> Result<Object, Error> {
    let child = |name: &str| xml.children().find(|n| n.has_tag_name(name));
    let id = xml.attribute("uid").and_then(|v| v.parse().ok()).ok_or_else(|| Error("an object has no number".into()))?;
    let number = |element: &str, attribute: &str| child(element).and_then(|n| n.attribute(attribute)).map_or(0, decimal::parse);
    let text = |name: &str| child(name).and_then(|n| n.text()).map(str::trim);
    Ok(Object {
        id,
        template: text("Template").ok_or_else(|| Error(format!("object {id} has no template")))?.to_owned(),
        player: text("Player").and_then(|t| t.parse().ok()).unwrap_or(0),
        x: number("Position", "x"),
        z: number("Position", "z"),
        angle: number("Orientation", "y"),
        garrison: child("Garrison").into_iter().flat_map(|g| g.children()).filter_map(|n| n.attribute("uid")?.parse().ok()).collect(),
        groups: ["group", "group2"].map(|a| child("Obstruction").and_then(|n| n.attribute(a)).and_then(|v| v.parse().ok()).unwrap_or(0)),
    })
}
