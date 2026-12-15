#!/usr/bin/env bash
# Deletes the whole lab resource group. Remove any locks first.
set -euo pipefail
RG="${RG:-rg-storage-lab}"
echo "Locks in $RG (delete these first if any):"
az lock list -g "$RG" -o table || true
read -r -p "Delete resource group '$RG' and everything in it? [y/N] " ans
if [[ "$ans" == "y" || "$ans" == "Y" ]]; then
  az group delete -n "$RG" --yes --no-wait
  rm -rf "$HOME/storage-lab"
  echo "Deletion started. Check later: az group exists -n $RG"
fi
