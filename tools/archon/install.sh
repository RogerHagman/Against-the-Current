#!/bin/sh
# Install the cross-project Archon KPI pack into your home scope (~/.archon/workflows), so its cards show for
# every project, including "All projects". Then, in any project: archon workflow run kpi-prs [30d]
set -e
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$HOME/.archon/workflows/kpi/.shared"
cp "$here/kpi-prs.yaml" "$HOME/.archon/workflows/kpi-prs.yaml"
cp "$here/kpi/.shared/metric-views.json" "$HOME/.archon/workflows/kpi/.shared/metric-views.json"
echo "Installed kpi-prs and the KPI cards into $HOME/.archon/workflows"
