import psycopg
import logging
import re


def describe_failure(exc, comm, vals, max_rows_logged=3):
    """
    Build a short description of a failed SQL command.
    The batch passed to executemany can hold hundreds of thousands of rows,
    so the key reported by PostgreSQL in the DETAIL line is used 
    to pick out only the rows responsible for the failure.

    Parameters
    ----------
    exc: The exception raised by psycopg.
    comm: The file name and path for the sql command.
    vals: Values used as arguments for the sql command (tuple or list).
    max_rows_logged: The number of matching rows to display.

    Returns
    -------
    A string describing the failure.
    """

    # Matches the "Key (col, col)=(val, val) already exists." part of a
    # constraint-violation DETAIL line.
    KEY_PATTERN = re.compile(r'\((?P<cols>[^)]*)\)=\((?P<vals>[^)]*)\)')
    
    if isinstance(vals, list):
        what = f'{len(vals)} rows'
    elif vals:
        what = f'values {vals}'
    else:
        what = 'no values'
    lines = [f'Caught exception with command {comm} ({what}).']

    detail = getattr(getattr(exc, 'diag', None), 'message_detail', None)
    match = KEY_PATTERN.search(detail or '')
    if match is None or not isinstance(vals, list):
        return '\n'.join(lines)

    cols = [c.strip() for c in match.group('cols').split(',')]
    key = [v.strip() for v in match.group('vals').split(',')]
    if cols != ['run_number', 'event_no']:
        return '\n'.join(lines)

    hits = [(i, x) for i, x in enumerate(vals)
            if (str(x[0]), str(x[2])) == (key[0], key[1])]
    lines.append(f'Key (run_number, event_no)=({key[0]}, {key[1]}) '
                 f'matches {len(hits)} row(s) in this batch:')
    lines.extend(f'  [{i}] {x}' for i, x in hits[:max_rows_logged])
    if len(hits) > 1:
        identical = all(h[1] == hits[0][1] for h in hits)
        lines.append(f'  -> repeated within the log file (identical={identical}).')
    elif len(hits) == 1:
        lines.append('  -> already present in the database.')
    return '\n'.join(lines)

def command(curs, comm, vals=None):
    """
    Execute a command defined in an SQL file.
    
    Parameters
    ----------
    curs: The PostgreSQL cursor handle.
    comm: The file name and path for the sql command.
    vals: Values to use as arguments for the sql command (tuple).

    Returns
    -------
    None.
    """
    sql_command = open(comm, 'r').read()
    try:
        if isinstance(vals, list):
            curs.executemany(sql_command, vals)
        elif vals:
            curs.execute(sql_command, vals)
        else:
            curs.execute(sql_command)
    except Exception as e:
        logging.error(str(e)+'\n'+describe_failure(e, comm, vals))
