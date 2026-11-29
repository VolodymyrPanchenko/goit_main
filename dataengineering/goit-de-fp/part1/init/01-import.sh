#!/bin/bash
set -e
# Run only during first initialization, against the temporary MySQL socket server.
MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql --protocol=socket -uroot --local-infile=1 "$MYSQL_DATABASE" < /data/import.sql
