# v0.17 SQL Server provider

**Decision of December 10.** SQL Server is the second SQL backend for `from`. SQLite and SQL Server exercise one provider interface in the standard library. A first-party driver package, fetched through `with get`, implements the SQL Server side.

## Driver

Use the existing native With client from #3762. It provides the starting point for login, parameterized queries, typed rows and TDS 7.4 and 8.0 over `std.tls`. Preserve those capabilities as the client moves into the package. The proposed authentication paths are SQL logins and Entra ID access tokens.

The release requires an independent review of `std.tls` before claiming production connectivity to encrypted SQL Server and Azure SQL endpoints. Record the server configurations and authentication paths verified by the review.

## Query translation

The driver translates a common query into SQL Server syntax. For example, a row limit uses `TOP` where SQLite uses `LIMIT`. A With local becomes a bound parameter such as `@p1`. The provider maps database types to the requested With fields and identifies the offending column in a schema error.

Run equivalent queries against the in-memory, SQLite and SQL Server providers. Check bound values, null handling, type mappings, stable ordering with explicit tie breakers, limits and provider errors. Dialect choices belong to each provider.

## Acceptance

Run the SQL Server Linux container in its own integration lane on the Linux host. Populate the same tables used in the SQLite tests and compare typed results for every shared query. Verify that values containing SQL punctuation arrive unchanged as data. Exercise failed login and failed queries as well as successful connections.

Record a manual Azure SQL run with the client version, encryption mode, authentication method and results. Keep credentials out of the report.
