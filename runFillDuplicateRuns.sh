#!/bin/bash
#
# Manually fill the trigger database for runs whose trigger logs contain
# identical duplicated triggers. Exact repeats are dropped before insertion;
# a run is skipped (left unprocessed) if an event number repeats with
# different content.
#
# The runs must have stub=FALSE and processed=FALSE in the triggerlog table
# to be picked up. Other pending logs are processed as usual.
#
# Usage: ./runFillDuplicateRuns.sh RUN [RUN ...]

if [[ $# -lt 1 ]]; then
    echo "Usage: $0 RUN [RUN ...]"
    exit 1
fi

for run in "$@"; do
    if ! [[ $run =~ ^[0-9]+$ ]]; then
        echo "Error: '$run' is not a valid run number."
        exit 1
    fi
done

export HOSTNAME=$(hostname)
host=$(hostname | awk -F'.' '{print $1}')
timestamp=`date +%Y_%m_%d`
now=`date "+%Y-%m-%d %T"`

LOGFILE="/daq/log/triggerdb/triggerdb_dedup_${host}_${timestamp}.log"
PYTHON_ENV="/home/nfs/icarus/triggerDB/pyenv"

if [[ ! -d $PYTHON_ENV ]]; then
    echo "Error: python environment $PYTHON_ENV not found. Run runFillTriggerDatabase.sh once to create it."
    exit 1
fi
source $PYTHON_ENV/bin/activate

echo "$now : Executing fill_database.py with duplicate removal for runs: $*" | tee -a $LOGFILE
python3 -u /home/nfs/icarus/triggerDB/fill_database.py --dedup-runs "$@" 2>&1 | tee -a $LOGFILE
status=${PIPESTATUS[0]}

now=`date "+%Y-%m-%d %T"`
echo "$now : Done (exit code $status). Details in the triggerdb_${host}_${timestamp}.log file." | tee -a $LOGFILE
exit $status
