#[path = "../model.rs"]
mod model;
use model::{Payment, observe};

fn main() {
    let before = Payment::authorized();
    use model::CaptureError;
    let current = before.capture(100).unwrap();
    match current.capture(100) {
        Ok(after) => {
            observe("current", &after);
        }
        Err(CaptureError::InvalidState) => {
            println!("rejected invalid_state");
            observe("current", &current);
        }
        Err(unexpected) => panic!("unexpected domain error: {unexpected:?}"),
    }
}
