#!/bin/bash -e
# pi-gen Stage 3: kopiert die App ins Image und installiert sie.
install -m 755 -o root -g root "${ROOTFS_DIR}/../zeiterfassung/deploy/install.sh" \
  "${ROOTFS_DIR}/tmp/install.sh"
on_chroot << EOF
/tmp/install.sh
EOF
