// SPDX-License-Identifier: AGPL-3.0-or-later
// Consistent copies of the wallet files for `zeld backup` and putting them back for `zeld restore`.
use std::{
    fs, io,
    os::unix::fs::{MetadataExt, PermissionsExt, chown},
    path::Path,
};

use rusqlite::Connection;

/// Folder inside the data folder, the `zeld` CLI copies it out of the container and back
pub const SNAPSHOT_DIR: &str = "snapshot";
const DATABASES: [&str; 2] = ["zeld.sqlite", "wallet.sqlite"];
const SEED_FILE: &str = "seed.age";
/// Files SQLite keeps next to a database, old ones would mix with a restored database
const SQLITE_SIDE_FILES: [&str; 3] = ["-wal", "-shm", "-journal"];

/// Runs `zeld-wallet snapshot create|restore|remove`.
pub fn run(data_dir: &Path, action: Option<&str>) -> Result<(), String> {
    match action {
        Some("create") => create(data_dir).map_err(|cause| format!("snapshot failed: {cause}")),
        Some("restore") => restore(data_dir).map_err(|cause| format!("restore failed: {cause}")),
        Some("remove") => {
            remove_dir_if_exists(&data_dir.join(SNAPSHOT_DIR)).map_err(|c| c.to_string())
        }
        _ => Err("usage: zeld-wallet snapshot create|restore|remove".into()),
    }
}

/// Copies the databases and the encrypted seed into `snapshot/` while the service keeps running.
fn create(data_dir: &Path) -> Result<(), Box<dyn std::error::Error>> {
    let target = data_dir.join(SNAPSHOT_DIR);
    remove_dir_if_exists(&target)?;
    fs::create_dir(&target)?;
    fs::set_permissions(&target, fs::Permissions::from_mode(0o700))?;
    for name in DATABASES {
        let source = data_dir.join(name);
        // The wallet may not be created yet
        if !source.exists() {
            continue;
        }
        // VACUUM INTO reads one consistent state even while the service writes, nothing is locked
        let destination = target.join(name);
        let destination = destination.to_str().ok_or("the data folder path is not UTF-8")?;
        Connection::open(&source)?.execute("VACUUM INTO ?1", [destination])?;
        fs::set_permissions(target.join(name), fs::Permissions::from_mode(0o600))?;
    }
    let seed = data_dir.join(SEED_FILE);
    if seed.exists() {
        fs::copy(&seed, target.join(SEED_FILE))?;
    }
    Ok(())
}

/// Replaces the wallet files with the ones in `snapshot/`. The service must be stopped.
fn restore(data_dir: &Path) -> Result<(), Box<dyn std::error::Error>> {
    let source = data_dir.join(SNAPSHOT_DIR);
    // !Critically dangerous: without this check a broken backup would delete the only copy of the seed
    if !source.join(SEED_FILE).exists() {
        return Err(
            format!("{SNAPSHOT_DIR}/{SEED_FILE} is missing, the current files are kept").into()
        );
    }
    for name in DATABASES {
        remove_file_if_exists(&data_dir.join(name))?;
        for suffix in SQLITE_SIDE_FILES {
            remove_file_if_exists(&data_dir.join(format!("{name}{suffix}")))?;
        }
    }
    // Restore runs as root, the files must belong to the user that runs the service
    let owner = fs::metadata(data_dir)?;
    for entry in fs::read_dir(&source)? {
        let entry = entry?;
        let destination = data_dir.join(entry.file_name());
        fs::rename(entry.path(), &destination)?;
        chown(&destination, Some(owner.uid()), Some(owner.gid()))?;
        fs::set_permissions(&destination, fs::Permissions::from_mode(0o600))?;
    }
    fs::remove_dir(&source)?;
    Ok(())
}

fn remove_dir_if_exists(path: &Path) -> io::Result<()> {
    match fs::remove_dir_all(path) {
        Err(error) if error.kind() == io::ErrorKind::NotFound => Ok(()),
        result => result,
    }
}

fn remove_file_if_exists(path: &Path) -> io::Result<()> {
    match fs::remove_file(path) {
        Err(error) if error.kind() == io::ErrorKind::NotFound => Ok(()),
        result => result,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn write_database(path: &Path, value: &str) -> Connection {
        let connection = Connection::open(path).unwrap();
        connection.pragma_update(None, "journal_mode", "WAL").unwrap();
        connection.execute("CREATE TABLE IF NOT EXISTS payment (key TEXT)", []).unwrap();
        connection.execute("INSERT INTO payment VALUES (?1)", [value]).unwrap();
        connection
    }

    fn read_keys(path: &Path) -> Vec<String> {
        let connection = Connection::open(path).unwrap();
        let mut query = connection.prepare("SELECT key FROM payment ORDER BY key").unwrap();
        query.query_map([], |row| row.get(0)).unwrap().map(Result::unwrap).collect()
    }

    #[test]
    fn snapshot_and_restore_bring_back_the_saved_state() {
        let dir = crate::test_dir();
        // The connection stays open, like in the running service
        let open = write_database(&dir.join("zeld.sqlite"), "salary:1");
        fs::write(dir.join(SEED_FILE), b"encrypted seed").unwrap();

        run(&dir, Some("create")).unwrap();
        write_database(&dir.join("zeld.sqlite"), "salary:2");
        fs::write(dir.join(SEED_FILE), b"another seed").unwrap();
        drop(open);

        run(&dir, Some("restore")).unwrap();
        assert_eq!(read_keys(&dir.join("zeld.sqlite")), ["salary:1"]);
        assert_eq!(fs::read(dir.join(SEED_FILE)).unwrap(), b"encrypted seed");
        assert!(!dir.join(SNAPSHOT_DIR).exists());
        assert!(!dir.join("zeld.sqlite-wal").exists());
    }

    #[test]
    fn restore_without_a_seed_keeps_the_current_files() {
        let dir = crate::test_dir();
        write_database(&dir.join("zeld.sqlite"), "salary:1");
        fs::write(dir.join(SEED_FILE), b"current seed").unwrap();
        fs::create_dir(dir.join(SNAPSHOT_DIR)).unwrap();

        assert!(run(&dir, Some("restore")).is_err());
        assert_eq!(fs::read(dir.join(SEED_FILE)).unwrap(), b"current seed");
        assert_eq!(read_keys(&dir.join("zeld.sqlite")), ["salary:1"]);
    }

    #[test]
    fn snapshot_of_an_empty_wallet_is_empty() {
        let dir = crate::test_dir();
        run(&dir, Some("create")).unwrap();
        assert_eq!(fs::read_dir(dir.join(SNAPSHOT_DIR)).unwrap().count(), 0);
        run(&dir, Some("remove")).unwrap();
        assert!(!dir.join(SNAPSHOT_DIR).exists());
    }
}
