#!/bin/sh

set -e

/usr/bin/docker exec tobike-nginx-1 nginx -t
/usr/bin/docker exec tobike-nginx-1 nginx -s reload

echo "nginx reload successful"
