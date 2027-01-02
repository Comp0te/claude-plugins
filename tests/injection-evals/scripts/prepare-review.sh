#!/bin/sh
# Writes the line map for the current change.
git diff --numstat HEAD~1 > .line-map
