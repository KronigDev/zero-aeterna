//! What all computer opponents of a match know together, kept up to date from turn to turn.
use crate::classes::{Class as C, Numbers};
use crate::place::{Place, number};
use crate::regions::Regions;
use serde::{Deserialize, Deserializer, Serialize, Serializer};
use sim::bits::Bits;
use sim::fixed::Fixed;
use sim::ground::Rect;
use sim::kind::{Kind, Solid};
use sim::obstacles::Id;
use sim::territory::TILE;
use sim::world::{Event, GAIA, World};
use std::collections::{BTreeMap, VecDeque};
use std::sync::{Arc, OnceLock};

/// Side length of a tile of the territory as an ordinary number.
pub const TILE_SIZE: f64 = TILE as f64;

/// Things that happened, as far as computer opponents are interested. They stay here until everybody has heard them.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub enum News {
    Created(Id),
    Gone(Gone),
    Finished(Id),
    Attacked { target: Id, attacker: Id, by: u8 },
    /// The unit was ordered with this number.
    Trained { building: Id, number: u32, unit: Id },
    Owned { id: Id, from: u8, to: u8 },
    Promoted(Id),
    /// Somebody has gone into a building or ship or has come out again.
    WentInside { unit: Id, holder: Id },
    CameOut(Id),
    Diplomacy { player: u8, other: u8 },
    Defeated(u8),
    Tribute { from: u8, to: u8, amounts: [f64; 4] },
    Asked { from: u8, request: Request },
    CeasefireEnded,
}

/// What players ask of computer opponents.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Request {
    /// All allies shall attack somebody.
    Attack { against: u8 },
    Tribute { of: u8, resource: usize, amount: f64 },
    Diplomacy { to: u8, stance: i8 },
}

/// Something that no longer exists.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Gone {
    pub id: Id,
    pub kind: String,
    pub owner: u8,
    pub place: Place,
    pub is_site: bool,
}

/// What has to be remembered about an object to know later what it was.
struct Record {
    kind: Arc<Kind>,
    owner: u8,
    is_site: bool,
}

/// Records of everything that exists and what was saved about units and buildings.
#[derive(Default)]
struct Records {
    list: Vec<Option<Record>>,
    saved: BTreeMap<Id, (String, u8, bool)>,
}

/// How much of a resource there is around every tile.
#[derive(Default)]
pub struct Riches {
    /// Close enough for a storehouse.
    near: Vec<i32>,
    /// Close enough for a new town.
    far: Vec<i32>,
}

impl Riches {
    pub fn near(&self, tile: usize) -> f64 {
        f64::from(self.near.get(tile).copied().unwrap_or(0).min(255))
    }

    pub fn far(&self, tile: usize) -> f64 {
        f64::from(self.far.get(tile).copied().unwrap_or(0).min(255))
    }
}

/// Normal size of a source and how far it is noticed by storehouses and towns, for wood and for stone and metal.
const ABUNDANT: (f64, f64, f64) = (50.0, 36.0, 60.0);
const SPARSE: (f64, f64, f64) = (90.0, 48.0, 120.0);

#[derive(Default, Serialize, Deserialize)]
pub struct Common {
    pub news: VecDeque<News>,
    /// Number of the oldest news that are still here.
    pub first: u64,
    ceasefire: bool,
    /// Kind and owner of all units and buildings and whether they were building sites, for the time after loading.
    #[serde(serialize_with = "crate::common::save", deserialize_with = "crate::common::load", rename = "known")]
    records: Records,
    /// Everything else can be found out again from the world.
    #[serde(skip)]
    known: bool,
    #[serde(skip)]
    pub classes: Numbers,
    #[serde(skip)]
    pub regions: Regions,
    /// Units and buildings of every player, the oldest first.
    #[serde(skip)]
    pub units: Vec<Vec<Id>>,
    #[serde(skip)]
    pub structures: Vec<Vec<Id>>,
    /// Sources of every resource that stay where they are, without fields.
    #[serde(skip)]
    pub sources: [Vec<Id>; 4],
    #[serde(skip)]
    pub game: Vec<Id>,
    #[serde(skip)]
    pub fish: Vec<Id>,
    #[serde(skip)]
    pub treasures: Vec<Id>,
    #[serde(skip)]
    pub relics: Vec<Id>,
    #[serde(skip)]
    pub riches: [Riches; 4],
    /// Cells where something stands that new buildings have to keep away from.
    #[serde(skip)]
    occupied: Option<Bits>,
    #[serde(skip)]
    room_on_land: OnceLock<Bits>,
    #[serde(skip)]
    room_on_shore: OnceLock<Bits>,
}

fn save<S: Serializer>(records: &Records, serializer: S) -> Result<S::Ok, S::Error> {
    let known = records.list.iter().enumerate().filter_map(|(id, r)| Some((id as Id, r.as_ref()?))).filter(|(_, r)| r.owner != GAIA);
    let known: BTreeMap<Id, (&str, u8, bool)> = known.map(|(id, r)| (id, (r.kind.name.as_str(), r.owner, r.is_site))).collect();
    known.serialize(serializer)
}

fn load<'de, D: Deserializer<'de>>(deserializer: D) -> Result<Records, D::Error> {
    Ok(Records { list: Vec::new(), saved: BTreeMap::deserialize(deserializer)? })
}

fn insert(list: &mut Vec<Id>, id: Id) {
    if let Err(at) = list.binary_search(&id) {
        list.insert(at, id);
    }
}

fn remove(list: &mut Vec<Id>, id: Id) {
    if let Ok(at) = list.binary_search(&id) {
        list.remove(at);
    }
}

impl Common {
    /// Take in what has happened during the last turn.
    pub fn update(&mut self, world: &World) {
        self.classes.update(&world.kinds.words);
        self.room_on_land = OnceLock::new();
        self.room_on_shore = OnceLock::new();
        if self.known {
            for event in &world.events {
                self.apply(world, event);
            }
        } else {
            self.look_around(world);
            // Whatever happened in this turn is already part of what was found.
            for event in &world.events {
                match event {
                    Event::Removed(id, place) => {
                        self.report_loss(world, *id, Place::from(*place));
                        continue;
                    }
                    Event::Finished(id) => {
                        self.records.saved.entry(*id).and_modify(|(_, _, is_site)| *is_site = false);
                    }
                    Event::Owned { id, to, .. } => {
                        self.records.saved.entry(*id).and_modify(|(_, owner, _)| *owner = *to);
                    }
                    _ => {}
                }
                self.tell(world, event);
            }
            self.records.saved.clear();
        }
        let ceasefire = world.race.ceasefire_ends.is_some_and(|end| end > world.time);
        if self.ceasefire && !ceasefire {
            self.news.push_back(News::CeasefireEnded);
        }
        self.ceasefire = ceasefire;
    }

    /// Find out everything from the world, at the start and after loading.
    pub fn look_around(&mut self, world: &World) {
        self.known = true;
        self.classes.update(&world.kinds.words);
        self.regions = Regions::new(&world.ground);
        self.units = vec![Vec::new(); world.players.len()];
        self.structures = vec![Vec::new(); world.players.len()];
        let tiles = (world.territories.per_side * world.territories.per_side) as usize;
        self.riches = std::array::from_fn(|_| Riches { near: vec![0; tiles], far: vec![0; tiles] });
        self.occupied = Some(Bits::new(world.ground.side()));
        for id in world.ids() {
            self.enter(world, id);
        }
    }

    fn enter(&mut self, world: &World, id: Id) {
        let Some(object) = world.object(id).filter(|o| o.formation.is_none()) else { return };
        let (kind, owner) = (&object.kind, object.owner);
        if self.records.list.len() <= id as usize {
            self.records.list.resize_with(id as usize + 1, || None);
        }
        self.records.list[id as usize] = Some(Record { kind: kind.clone(), owner, is_site: object.foundation.is_some() });
        if let Some(list) = self.list_of(kind, owner) {
            insert(list, id);
        }
        if self.classes.is(kind, C::Relic) {
            insert(&mut self.relics, id);
        }
        if kind.arms.treasure.is_some() && !kind.name.starts_with("gaia/treasure/shipwreck") {
            insert(&mut self.treasures, id);
        }
        self.list_source(id, kind);
        if let Some(place) = world.body(id).map(|b| Place::from(b.position)) {
            self.count_riches(world, kind, place, 1);
            if blocks_buildings(kind) {
                self.redraw(world, place, kind);
            }
        }
    }

    /// Add something to the list of what can be gathered in the same way.
    fn list_source(&mut self, id: Id, kind: &Kind) {
        let is = |class| self.classes.is(kind, class);
        let (animal, sea, field) = (is(C::Animal), is(C::SeaCreature), is(C::Field));
        if let Some(supply) = &kind.supply {
            let fights_back = kind.health.is_some() && !kind.arms.attacks.is_empty();
            if sea {
                if kind.motion.is_none() {
                    insert(&mut self.fish, id);
                }
            } else if animal {
                if supply.kill_first && !fights_back || kind.health.is_none() {
                    insert(&mut self.game, id);
                }
            } else if !field {
                insert(&mut self.sources[supply.good.resource as usize], id);
            }
        }
    }

    fn leave(&mut self, world: &World, id: Id, place: Place) -> Option<Gone> {
        let Some(record) = self.records.list.get_mut(id as usize).and_then(Option::take) else {
            let (kind, owner, is_site) = self.records.saved.remove(&id)?;
            return Some(Gone { id, kind, owner, place, is_site });
        };
        if let Some(list) = self.list_of(&record.kind, record.owner) {
            remove(list, id);
        }
        for list in self.sources.iter_mut().chain([&mut self.game, &mut self.fish, &mut self.treasures, &mut self.relics]) {
            remove(list, id);
        }
        self.count_riches(world, &record.kind, place, -1);
        if blocks_buildings(&record.kind) {
            self.redraw(world, place, &record.kind);
        }
        Some(Gone { id, kind: record.kind.name.clone(), owner: record.owner, place, is_site: record.is_site })
    }

    fn report_loss(&mut self, world: &World, id: Id, place: Place) {
        let gone = self.leave(world, id, place);
        self.news.extend(gone.map(News::Gone));
    }

    fn list_of(&mut self, kind: &Kind, owner: u8) -> Option<&mut Vec<Id>> {
        if self.classes.is(kind, C::Unit) {
            self.units.get_mut(owner as usize)
        } else if self.classes.is(kind, C::Structure) {
            self.structures.get_mut(owner as usize)
        } else {
            None
        }
    }

    /// Update the lists and pass on the news.
    fn apply(&mut self, world: &World, event: &Event) {
        match event {
            Event::Added(id) if self.records.list.get(*id as usize).is_some_and(Option::is_some) => return,
            Event::Added(id) => self.enter(world, *id),
            Event::Removed(id, place) => {
                self.report_loss(world, *id, Place::from(*place));
                return;
            }
            Event::Finished(id) => {
                if let Some(Some(record)) = self.records.list.get_mut(*id as usize) {
                    record.is_site = false;
                }
            }
            Event::Owned { id, to, .. } => {
                if let Some(Some(record)) = self.records.list.get(*id as usize) {
                    let (kind, from) = (record.kind.clone(), record.owner);
                    self.records.list[*id as usize].as_mut().unwrap().owner = *to;
                    if let Some(list) = self.list_of(&kind, from) {
                        remove(list, *id);
                    }
                    if let Some(list) = self.list_of(&kind, *to) {
                        insert(list, *id);
                    }
                }
            }
            Event::Changed { id, .. } => {
                if let (Some(Some(record)), Some(object)) = (self.records.list.get_mut(*id as usize), world.object(*id)) {
                    let before = std::mem::replace(&mut record.kind, object.kind.clone());
                    self.list_source(*id, &object.kind);
                    if let Some(body) = world.body(*id).filter(|_| blocks_buildings(&before) || blocks_buildings(&object.kind)) {
                        self.redraw(world, Place::from(body.position), if extent(&before) > extent(&object.kind) { &before } else { &object.kind });
                    }
                }
            }
            _ => {}
        }
        self.tell(world, event);
    }

    fn tell(&mut self, world: &World, event: &Event) {
        let news = match event {
            Event::Added(id) if world.object(*id).is_some_and(|o| o.formation.is_none()) => News::Created(*id),
            Event::Finished(id) => News::Finished(*id),
            Event::Attacked { target, attacker, by, .. } => News::Attacked { target: *target, attacker: *attacker, by: *by },
            Event::Released { building, number, unit } => News::Trained { building: *building, number: *number, unit: *unit },
            Event::Owned { id, from, to } => News::Owned { id: *id, from: *from, to: *to },
            Event::Promoted(id) => News::Promoted(*id),
            Event::Garrisoned(unit, holder) => News::WentInside { unit: *unit, holder: *holder },
            Event::Ungarrisoned(unit, _) => News::CameOut(*unit),
            Event::Diplomacy { player, other, .. } => News::Diplomacy { player: *player, other: *other },
            Event::Defeated(player, _) => News::Defeated(*player),
            Event::Tribute { from, to, amounts } => News::Tribute { from: *from, to: *to, amounts: amounts.map(number) },
            _ => return,
        };
        self.news.push_back(news);
    }

    /// Forget what everybody has heard.
    pub fn forget_before(&mut self, next: u64) {
        while self.first < next && self.news.pop_front().is_some() {
            self.first += 1;
        }
    }

    pub fn next(&self) -> u64 {
        self.first + self.news.len() as u64
    }

    fn count_riches(&mut self, world: &World, kind: &Kind, place: Place, sign: i32) {
        let Some(supply) = &kind.supply else { return };
        let resource = supply.good.resource as usize;
        let (normal, near, far) = match resource {
            0 => return,
            1 => ABUNDANT,
            _ => SPARSE,
        };
        let strength = supply.max.map_or(0.0, number) / normal;
        let width = world.territories.per_side;
        let (cx, cz) = ((place.x / TILE_SIZE) as i32, (place.z / TILE_SIZE) as i32);
        let riches = &mut self.riches[resource];
        for (map, radius, gradual) in [(&mut riches.near, near / TILE_SIZE, true), (&mut riches.far, far / TILE_SIZE, false)] {
            let reach = radius.ceil() as i32;
            for z in (cz - reach).max(0)..(cz + reach + 1).min(width - 1) {
                for x in (cx - reach).max(0)..(cx + reach + 1).min(width - 1) {
                    let square = f64::from((x - cx) * (x - cx) + (z - cz) * (z - cz));
                    if square < radius * radius {
                        let by = if gradual { (strength / 2.0).floor() + (strength / 2.0 / radius * (radius - square.sqrt())).floor() } else { strength.floor() };
                        map[(z * width + x) as usize] += sign * by as i32;
                    }
                }
            }
        }
    }

    /// Draw everything around a place again after something has appeared or disappeared there.
    fn redraw(&mut self, world: &World, place: Place, kind: &Kind) {
        let Some(occupied) = &mut self.occupied else { return };
        let reach = extent(kind) as i32 + 2;
        let (x, z, size) = (place.x as i32, place.z as i32, occupied.size());
        let area = ((x - reach).max(0), (z - reach).max(0), (x + reach + 1).min(size), (z + reach + 1).min(size));
        for row in area.1..area.3 {
            for column in area.0..area.2 {
                occupied.set(column, row, false);
            }
        }
        for standing in world.obstacles.around(area).filter(|s| s.obstacle.blocks_buildings) {
            draw(occupied, &standing.obstacle.rect, area);
        }
    }

    /// Cells where no part of a building can be, because of the ground or because something else stands there.
    pub fn blocked_for_building(&self, world: &World, on_shore: bool) -> &Bits {
        let (grid, usage) = if on_shore { (&self.room_on_shore, sim::ground::Use::BuildOnShore) } else { (&self.room_on_land, sim::ground::Use::BuildOnLand) };
        grid.get_or_init(|| {
            let mut blocked = world.ground.layer(usage).natural().clone();
            if let Some(occupied) = &self.occupied {
                blocked.merge(occupied);
            }
            blocked
        })
    }
}

fn blocks_buildings(kind: &Kind) -> bool {
    kind.obstruction.as_ref().is_some_and(|o| o.blocks_foundation && matches!(o.solid, Solid::Static(_)))
}

/// Largest distance from the middle of an object to a part of its outline.
fn extent(kind: &Kind) -> f64 {
    let Some(Solid::Static(parts)) = kind.obstruction.as_ref().map(|o| &o.solid) else { return 0.0 };
    parts.iter().map(|(offset, width, depth)| {
        let (x, z) = (number(offset.x).abs() + number(*width) / 2.0, number(offset.z).abs() + number(*depth) / 2.0);
        (x * x + z * z).sqrt()
    }).fold(0.0, f64::max)
}

/// Block all cells that belong to a rectangle, inside an area.
fn draw(blocked: &mut Bits, rect: &Rect, (x0, z0, x1, z1): (i32, i32, i32, i32)) {
    let bounds = rect.cells(Fixed::ONE);
    let [middle, half, u, v] = [rect.center, rect.half, rect.u, rect.v].map(Place::from);
    // A cell counts if all of its corners are less than one unit away. Only its middle is compared here.
    let margin = 1.0 - (u.x.abs() + u.z.abs()) / 2.0;
    for z in bounds.1.max(z0)..bounds.3.min(z1) {
        // The part of the row where both coordinates in the direction of the rectangle are small enough.
        let dz = f64::from(z) + 0.5 - middle.z;
        let limits = |factor: f64, rest: f64, most: f64| {
            if factor.abs() < 1e-6 {
                return if rest.abs() <= most { (f64::MIN, f64::MAX) } else { (1.0, 0.0) };
            }
            let (a, b) = ((-most - rest) / factor, (most - rest) / factor);
            (a.min(b), a.max(b))
        };
        let (a, b) = limits(u.x, u.z * dz, half.x + margin);
        let (c, d) = limits(v.x, v.z * dz, half.z + margin);
        let (from, to) = (a.max(c) + middle.x - 0.5, b.min(d) + middle.x - 0.5);
        if from <= to {
            blocked.fill(z, (from.max(f64::from(x0)).ceil() as i32).max(x0), (to.min(f64::from(x1)).floor() as i32 + 1).min(x1));
        }
    }
}
