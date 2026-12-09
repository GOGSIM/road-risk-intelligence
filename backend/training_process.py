"""Own a worker tree, never find/kill a process by a persisted PID."""
import os
import signal
from uuid import uuid4

if os.name=='nt':
    import ctypes as c
    from ctypes import wintypes as w
    class Basic(c.Structure):
        _fields_=[('PerProcessUserTimeLimit',c.c_longlong),('PerJobUserTimeLimit',c.c_longlong),('LimitFlags',w.DWORD),('MinimumWorkingSetSize',c.c_size_t),('MaximumWorkingSetSize',c.c_size_t),('ActiveProcessLimit',w.DWORD),('Affinity',c.c_size_t),('PriorityClass',w.DWORD),('SchedulingClass',w.DWORD)]
    class IO(c.Structure):
        _fields_=[(name,c.c_ulonglong) for name in ['ReadOperationCount','WriteOperationCount','OtherOperationCount','ReadTransferCount','WriteTransferCount','OtherTransferCount']]
    class Extended(c.Structure):
        _fields_=[('BasicLimitInformation',Basic),('IoInfo',IO),('ProcessMemoryLimit',c.c_size_t),('JobMemoryLimit',c.c_size_t),('PeakProcessMemoryUsed',c.c_size_t),('PeakJobMemoryUsed',c.c_size_t)]
    class Accounting(c.Structure):
        _fields_=[(name,c.c_longlong) for name in ['TotalUserTime','TotalKernelTime','ThisPeriodTotalUserTime','ThisPeriodTotalKernelTime']]+[(name,w.DWORD) for name in ['TotalPageFaultCount','TotalProcesses','ActiveProcesses','TotalTerminatedProcesses']]
    kernel=c.WinDLL('kernel32',use_last_error=True)
    for name,args,result in [('CreateJobObjectW',[c.c_void_p,w.LPCWSTR],w.HANDLE),('SetInformationJobObject',[w.HANDLE,c.c_int,c.c_void_p,w.DWORD],w.BOOL),('AssignProcessToJobObject',[w.HANDLE,w.HANDLE],w.BOOL),('TerminateJobObject',[w.HANDLE,w.UINT],w.BOOL),('QueryInformationJobObject',[w.HANDLE,c.c_int,c.c_void_p,w.DWORD,c.c_void_p],w.BOOL),('CloseHandle',[w.HANDLE],w.BOOL)]:
        fn=getattr(kernel,name);fn.argtypes=args;fn.restype=result
    def checked(value):
        if not value: raise c.WinError(c.get_last_error())
        return value
    kernel.OpenJobObjectW.argtypes=[w.DWORD,w.BOOL,w.LPCWSTR];kernel.OpenJobObjectW.restype=w.HANDLE
    kernel.GetCurrentProcess.argtypes=[];kernel.GetCurrentProcess.restype=w.HANDLE
    kernel.IsProcessInJob.argtypes=[w.HANDLE,w.HANDLE,c.POINTER(w.BOOL)];kernel.IsProcessInJob.restype=w.BOOL

def join_worker_job():
    """The actual venv interpreter joins before fitting, even if its launcher
    spawned it before the parent attached the launcher. No handle is inherited.
    If the parent died before this point, opening its random named job fails.
    """
    if os.name!='nt': return
    name=os.environ.get('ROAD_RISK_WORKER_JOB_NAME')
    if not name: raise RuntimeError('Missing trusted worker ownership')
    handle=checked(kernel.OpenJobObjectW(0x0001|0x0004,False,name))
    try:
        process=kernel.GetCurrentProcess();member=w.BOOL()
        checked(kernel.IsProcessInJob(process,handle,c.byref(member)))
        if not member.value: checked(kernel.AssignProcessToJobObject(handle,process))
    finally: kernel.CloseHandle(handle)

class WorkerTree:
    def __init__(self):
        self.process=None;self.handle=None
        self.name='Local\\RoadRisk_'+uuid4().hex
        if os.name=='nt':
            self.handle=checked(kernel.CreateJobObjectW(None,self.name))
            limits=Extended();limits.BasicLimitInformation.LimitFlags=0x2000
            try: checked(kernel.SetInformationJobObject(self.handle,9,c.byref(limits),c.sizeof(limits)))
            except BaseException: self.close();raise
    def attach(self,process):
        self.process=process
        if os.name=='nt': checked(kernel.AssignProcessToJobObject(self.handle,w.HANDLE(int(process._handle))))
    def active(self):
        if os.name=='nt' and self.handle:
            value=Accounting();checked(kernel.QueryInformationJobObject(self.handle,1,c.byref(value),c.sizeof(value),None));return value.ActiveProcesses
        return int(self.process is not None and self.process.poll() is None)
    def stop(self):
        if os.name=='nt' and self.handle: checked(kernel.TerminateJobObject(self.handle,1))
        elif self.process and self.process.poll() is None:
            os.killpg(self.process.pid,signal.SIGKILL)
    def close(self):
        if os.name=='nt' and self.handle: kernel.CloseHandle(self.handle);self.handle=None
