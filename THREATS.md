# Threat Thinking

The current implementation includes hardcoded users data in source files, ip addresses in events mock json files, with event-id and user-id in each event raw data. By moving part of the information to the environment variables, and another part to be in the database, we may prevent an attacker from reaching the data directly by taking it from the source code files.

An attacker may try to connect to the database to get users credentials, including emails and passwords. By hashing the users passwords and saving only the hashed values in the database, we can prevent direct passwords to being fetched directly by him,

Weak passwords are easier to guess by an attacker. In order to improve this weakness, I would add a stronger password validation for users, that includes different types of characters and a minimal length, with additional rate limiting so that the number of tries is limited.

Currently, ip addresses are being stored in raw data that is reachable to an attacker directly in raw data that is shown to the user by choosing an event or exporting a json of filtered events. We can restrict the access, by mapping those addresses to name of servers, while the actual ip addresses are not shown directly.

Another scenario is of an attacker that sees the events information, and act according to the known problems and their related machines, so he can steal information, or change permissions.

By restricting actions to admin role only, I can prevent an attacker from deleting users or events from the database, by having a non-admin role user.
