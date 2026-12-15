"""Exclusive, recoverable files for the PI trial; partial logs never imply success."""
import hashlib
import json
import os
from pathlib import Path


def write_json_new(path, value):
    path=Path(path)
    if path.exists():raise FileExistsError(path)
    partial=path.with_name(path.name+'.pending')
    data=json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False).encode('utf-8')
    with partial.open('xb') as stream:
        stream.write(data);stream.flush();os.fsync(stream.fileno())
    json.loads(partial.read_text('utf-8'))
    # Single owner, new output directory. Windows rename refuses replacement.
    if path.exists():raise FileExistsError(path)
    partial.rename(path)


class TrialWriter:
    def __init__(self, folder):
        self.folder=Path(folder);self.path=self.folder/'control.jsonl.partial'
        self.stream=self.path.open('x',encoding='utf-8');self.count=0

    def append(self, row):
        self.stream.write(json.dumps(row,allow_nan=False)+'\n')
        self.stream.flush();self.count+=1

    def close(self, complete):
        self.stream.flush();os.fsync(self.stream.fileno());self.stream.close()
        if complete:
            dest=self.folder/'control.jsonl'
            if dest.exists():raise FileExistsError(dest)
            # Fully parse before marking complete; never accept truncated last line.
            with self.path.open(encoding='utf-8') as stream:
                if sum(1 for line in stream if json.loads(line) is not None)!=self.count:
                    raise ValueError('CONTROL_LOG_COUNT')
            self.path.rename(dest);self.path=dest
        return dict(path=self.path.name,rows=self.count,complete=complete,
                    sha256=hashlib.sha256(self.path.read_bytes()).hexdigest())
