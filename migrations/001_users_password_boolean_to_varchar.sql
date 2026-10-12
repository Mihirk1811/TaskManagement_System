ALTER TABLE users
ALTER COLUMN password TYPE VARCHAR
USING password::text;
