# Rehearse a Ralph upgrade and recovery

An upgrade changes the database, not just the application image. Before upgrading a running installation, restore a backup into an isolated Compose project and use it to prove both the upgrade and the way back.

This procedure was exercised with MySQL and local attachment storage on Ubuntu 24.04. The Django 4.2 to 5.2 transition was tested with synthetic inventory. PostgreSQL passed the application test suite; the operator restore steps in this guide have not been rehearsed on PostgreSQL. Object storage, external workers, and site-specific add-ons need their own recovery checks.

## Record what is running

- Record the exact application and static-file image versions or digests, the database version, and the Compose project name. Avoid `latest` for an upgrade or rollback.
- Identify the database and attachment storage. For the stock Compose setup, the database is the `db` service and local attachments are under `/var/local/ralph/media` in the web container. Static files can be rebuilt from the matching release; attachments cannot.
- Keep a protected copy of the Compose configuration and the settings required to start the old version. Keep secrets out of the evidence report and repository.

## Back up database and media together

1. Take the backup during a maintenance window. Stop or pause Ralph and any worker or integration that writes to the database or attachment store, but leave the database available for the dump.
2. Confirm the selected database and server before dumping it. Use your database's supported backup tool, writing the dump and media archive to the same dated backup directory. For MySQL, a logical dump can use `mysqldump --single-transaction --no-tablespaces --set-gtid-purged=OFF`; confirm any additional options your database requires. Use the site's configured secret mechanism rather than pasting passwords into commands.
3. Hash both files and save the checksums with the backup. Record the expected table or migration state, one known inventory item, and the checksum of one linked attachment. A nonempty dump file by itself does not prove it contains the intended database.
4. Restore the SQL and media to separate volumes in a new Compose project. The project must not inherit explicit or external names for the original volumes or network. Bind its web proxy only to loopback and use separate credentials. Verify which containers, mounts, and database you are targeting before restoring or running migrations.

## Run the rehearsal

Boot the restored copy with the same application and static-file versions as the source installation. Confirm that an administrator and a limited staff account can sign in. Search for the known asset, open its detail page, and download the linked attachment as an authorized user. Check that its checksum matches and that read-only staff see no edit controls.

Keep the original running installation out of this test:

1. In the rehearsal only, stop the web and proxy services, select the candidate application and matching static files, and keep the restored database available.
2. Run `docker compose run --rm web upgrade` **in the rehearsal project**. The `upgrade` entrypoint applies migrations and resynchronizes the menu. Use `init` only on a fresh database; it also creates the initial administrator. Starting the web service does not replace the migration step.
3. Start the candidate and check for unapplied migrations. Repeat the browser walkthrough in a fresh session as both roles. Confirm the record ID, attachment checksum, and staff permissions, and check for missing stylesheets, broken scripts, or changes in layout. Keep the logs if anything differs.

## Prove rollback separately

Start another disposable project with the **old** images and empty volumes. Restore the original SQL and media backup, verify checksums and table state, then start the old application. Do not point the old app at the upgraded database or run `init` against a restored copy.

Repeat login, search, record detail, permission, and attachment checks against the restored copy. Keep both version identifiers and what each check proved. If the backup cannot be restored and checked in a browser, hold the upgrade.

Returning to a pre-upgrade backup also returns the data to that backup's timestamp. For a real cutover, plan for any writes made after the backup before attempting rollback.
