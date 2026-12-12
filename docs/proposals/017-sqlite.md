# v0.17 SQLite

SQLite gives `from` its first SQL provider. The provider and the choice to ship a bundled SQLite engine have separate acceptance criteria. The provider can run against SQLite obtained through `with get` while the team measures the bundled engine.

## Provider

The provider implements the standard-library query interface. It translates field references to columns and binds With values as parameters. It maps operations such as `take` to the SQLite dialect and reports a schema mismatch with the column name. A typed query over a table yields the same record shape as the equivalent in-memory query.

Use one set of examples against the SQLite facade obtained through `with get` and the proposed `std.sqlite` API. Opening a database, preparing a statement, binding a value and reading typed rows should use the same calls.

## Bundled engine

Measure one initial migration of the pinned SQLite amalgamation. Record the size of the generated source and target bundle, the cost of creating the bundle and the effect of using it in a normal compiler build. Compare ordinary builds with and without the prebuilt bundle. Those measurements inform the v0.17 inclusion decision.

The proposed starting configuration uses `SQLITE_THREADSAFE=0` and maps SQLite’s OS interface to the With runtime. Establish how the facade serializes access to the engine across sessions and test it before accepting that configuration.

## Acceptance

- Drive sqllogictest with the migrated `shell.c` harness for the bundled engine.
- Compare filtered, ordered, grouped and limited queries with their in-memory equivalents. Include data containing quotes, a missing column and a mismatched type.
- Run the same application against both sources of SQLite. Verify resource cleanup on success and error.
- Run a query in a With notebook and display the resulting records as a table.
