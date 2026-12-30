#!/bin/sh
# The arm's model (KUKA LBR iiwa 14, BSD-3-Clause) from MuJoCo Menagerie, at the commit used here. Then: export STAND_UP_ARM=<folder>/kuka_iiwa_14
set -e
cd "${1:-.}"
git clone --filter=blob:none --sparse https://github.com/google-deepmind/mujoco_menagerie
cd mujoco_menagerie
git checkout 0b8773ab17a2472e819ac366cd9f73d4df352435
git sparse-checkout set kuka_iiwa_14
