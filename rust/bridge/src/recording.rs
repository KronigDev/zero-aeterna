//! Recordings of matches: all orders with the turn in which they were given. Together with the map and the settings that is
//! enough to see everything again.
use serde::{Deserialize, Serialize};
use sim::commands::Command;
use std::collections::HashMap;
use std::fs::File;
use std::io::{BufWriter, Write};
use std::path::Path;

/// The numbers of turns between two checksums; they show whether a recording still leads to the same match.
const CHECK_EVERY: u64 = 1500;
/// The file is brought up to date at least this often, in turns.
const FLUSH_EVERY: u64 = 25;

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Entry {
    pub turn: u64,
    pub orders: Vec<(u8, Command)>,
    /// State of the world before this turn, only now and then.
    pub checksum: Option<u64>,
}

/// Writes a recording while the match goes on, so that nothing is lost if the computer is switched off.
pub struct Recorder {
    file: BufWriter<File>,
    broken: bool,
}

impl Recorder {
    pub fn new(path: &Path) -> std::io::Result<Self> {
        Ok(Self { file: BufWriter::new(File::create(path)?), broken: false })
    }

    pub fn wants_checksum(turn: u64) -> bool {
        turn > 0 && turn.is_multiple_of(CHECK_EVERY)
    }

    pub fn write(&mut self, turn: u64, orders: &[(u8, Command)], checksum: Option<u64>) {
        if !self.broken && (!orders.is_empty() || checksum.is_some()) {
            let bytes = postcard::to_stdvec(&Entry { turn, orders: orders.to_vec(), checksum }).expect("orders can be written down");
            // A full disk must not end the match.
            self.broken = self.file.write_all(&(bytes.len() as u32).to_le_bytes()).and_then(|()| self.file.write_all(&bytes)).is_err();
        }
        if turn.is_multiple_of(FLUSH_EVERY) {
            self.broken |= self.file.flush().is_err();
        }
    }

    /// Mark the end, so that the recording is as long as the match.
    pub fn finish(&mut self, turn: u64, checksum: u64) {
        self.write(turn, &[], Some(checksum));
        let _ = self.file.flush();
    }
}

#[derive(Clone, Debug, Default)]
pub struct Recording {
    pub entries: HashMap<u64, Entry>,
    /// Number of the last turn.
    pub last: u64,
}

impl Recording {
    pub fn read(bytes: &[u8]) -> Self {
        let mut recording = Self::default();
        let mut rest = bytes;
        // The last entry may be incomplete if the game was ended by force.
        while let Some((length, tail)) = rest.split_first_chunk::<4>() {
            let Some((entry, tail)) = tail.split_at_checked(u32::from_le_bytes(*length) as usize) else { break };
            let Ok(entry) = postcard::from_bytes::<Entry>(entry) else { break };
            recording.last = recording.last.max(entry.turn);
            recording.entries.insert(entry.turn, entry);
            rest = tail;
        }
        recording
    }
}
