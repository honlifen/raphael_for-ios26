// Test doubles for the Vulkan device and allocator. The functions under test
// are extracted verbatim from the patched pinned runtime.
use std::cell::RefCell;
use std::sync::{Mutex, MutexGuard};
const MB: u64 = 1 << 20;
mod ash {
    pub struct Device;
}
mod vk {
    pub struct MemoryRequirements {
        pub size: u64,
        pub alignment: u64,
        pub memory_type_bits: u32,
    }
}
#[derive(Clone, Copy, PartialEq, Debug)]
enum Holds {
    Images,
    Buffers,
}
#[derive(PartialEq)]
enum Fit {
    Apart,
    Pooled,
}
#[derive(Debug, PartialEq, Clone, Copy)]
enum MemoryKind {
    Host,
    Device,
}
#[derive(Debug, PartialEq, Clone, Copy)]
enum Error {
    OutOfMemory(MemoryKind),
    Lost,
}
struct MemoryClass;
pub struct Counters;
type Placement = (u64, bool);
struct Block;
impl Block {
    unsafe fn release(self, _: &ash::Device) {}
}
struct Maker {
    block_bytes: u64,
}
thread_local! {
    static CALLS:RefCell<Vec<u64>>=RefCell::new(vec![]);
    static FAILURE:RefCell<Option<Error>>=RefCell::new(None);
}
impl Maker {
    fn make(
        &self,
        _: &ash::Device,
        _: u32,
        size: u64,
        _: Option<&Counters>,
    ) -> Result<Block, Error> {
        CALLS.with(|v| v.borrow_mut().push(size));
        if let Some(e) = FAILURE.with(|v| *v.borrow()) {
            return Err(e);
        }
        if size > 16 * MB {
            Err(Error::OutOfMemory(MemoryKind::Device))
        } else {
            Ok(Block)
        }
    }
}
impl Default for Memory {
    fn default() -> Self {
        Self {
            types: (),
            unified: false,
            misses: 0,
            returned: false,
            added: None,
            block_bytes: 24 * MB,
        }
    }
}
pub struct Memory {
    block_bytes: u64,
    types: (),
    unified: bool,
    misses: u32,
    returned: bool,
    added: Option<Placement>,
}
impl Memory {
    fn maker(&self) -> Maker {
        Maker {
            block_bytes: self.block_bytes,
        }
    }
    fn place_pooled(
        &mut self,
        _: &ash::Device,
        _: (Holds, u32),
        _: u64,
        _: u64,
        _: Option<&Counters>,
    ) -> Result<Option<Placement>, Error> {
        self.misses += 1;
        Ok(if self.returned && self.misses == 2 {
            Some((24 * MB, false))
        } else {
            None
        })
    }
    fn add_block(&mut self, _: (Holds, u32), _: Block, size: u64, own: bool, used: u64) -> usize {
        assert!(size >= used);
        self.added = Some((size, own));
        0
    }
    fn placement(&self, _: (Holds, u32), _: usize, _: u64, _: u64, _: bool) -> Placement {
        self.added.unwrap()
    }
    fn kept(&mut self, _: &ash::Device) -> Result<Vec<(Holds, u32)>, Error> {
        Ok(vec![(Holds::Images, 0)])
    }
    fn pool_ref(&self, _: Holds, _: u32) -> &Self {
        self
    }
    fn has_room(&self, _: u64) -> bool {
        false
    }
}
fn lock(m: &Mutex<Memory>) -> MutexGuard<'_, Memory> {
    m.lock().unwrap()
}
fn candidates(_: &(), _: u32, _: MemoryClass, _: bool) -> Vec<u32> {
    vec![0]
}
mod subject {
    use super::*;
    include!("functions.rs");
    pub(super) fn run(m: &Mutex<Memory>, n: u64, h: Holds, f: Fit) -> Result<Placement, Error> {
        place(
            m,
            &ash::Device,
            &vk::MemoryRequirements {
                size: n,
                alignment: 4096,
                memory_type_bits: 1,
            },
            MemoryClass,
            None,
            h,
            f,
        )
    }
}
use subject::run;
fn calls() -> Vec<u64> {
    CALLS.with(|c| c.take())
}
#[test]
fn fragmented() {
    let m = Mutex::default();
    let r = run(&m, 12 * MB, Holds::Images, Fit::Pooled);
    if cfg!(exact) {
        assert_eq!(r, Ok((12 * MB, true)));
        assert_eq!(calls(), [24 * MB, 12 * MB]);
    } else {
        assert_eq!(r, Err(Error::OutOfMemory(MemoryKind::Device)));
        assert_eq!(calls(), [24 * MB]);
    }
}
#[test]
fn returned() {
    let m = Mutex::new(Memory {
        returned: true,
        ..Default::default()
    });
    let result = run(&m, 10 * MB, Holds::Images, Fit::Pooled);
    if cfg!(recheck) {
        assert_eq!(result, Ok((24 * MB, false)));
        assert!(calls().is_empty());
    } else {
        assert!(!calls().is_empty())
    }
}
#[test]
fn apart_and_large() {
    let m = Mutex::default();
    assert_eq!(
        run(&m, 4 * MB, Holds::Images, Fit::Apart),
        Ok((4 * MB, true))
    );
    assert_eq!(
        run(&m, 13 * MB, Holds::Images, Fit::Pooled),
        Ok((13 * MB, true))
    );
    assert_eq!(calls(), [4 * MB, 13 * MB]);
}
#[test]
fn buffers_and_prewarm() {
    let m = Mutex::default();
    subject::keep_room(&m, &ash::Device, &Counters);
    assert_eq!(lock(&m).added, None);
    assert!(run(&m, 4 * MB, Holds::Buffers, Fit::Pooled).is_err());
    assert_eq!(calls(), [24 * MB, 24 * MB]);
}
#[test]
fn error_paths() {
    for e in [
        Error::Lost,
        Error::OutOfMemory(MemoryKind::Host),
        Error::OutOfMemory(MemoryKind::Device),
    ] {
        FAILURE.with(|f| *f.borrow_mut() = Some(e));
        let m = Mutex::default();
        assert_eq!(run(&m, 8 * MB, Holds::Images, Fit::Pooled), Err(e));
        assert_eq!(
            calls().len(),
            if cfg!(exact) && e == Error::OutOfMemory(MemoryKind::Device) {
                2
            } else {
                1
            }
        );
        assert_eq!(lock(&m).added, None);
    }
}
