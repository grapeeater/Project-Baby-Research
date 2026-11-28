"""Open the existing viewer at a registered investigation and its actual outcome."""
import argparse
import tkinter as tk

from stage2_viewer import OFFICIAL_II, Stage2Viewer


def open_job(app,path,domain,scenario,episode):
    app.load_trace(path)
    app.pause()
    app.session.start()
    try:
        while app.session.state == 'Running':
            item=app.session.step()
            if item and (item['domain'],item['scenario'],item['episode'],item['kind'])==(
                    domain,scenario,episode,'production'):
                break
        else:
            raise ValueError('That job does not exist in the recorded trace')
    finally:
        app.pause()
    app.tabs.select(app.investigations)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seed',type=int,default=3109)
    p.add_argument('--domain',default='parcel',choices=['parcel','stream'])
    p.add_argument('--scenario',default='stable')
    p.add_argument('--job',type=int,default=4)
    p.add_argument('--method',default='baby')
    a=p.parse_args()
    path=OFFICIAL_II/'traces'/f'{a.seed}-{a.method}.jsonl.gz'
    if not path.is_file():
        p.error('missing registered trace')
    root=tk.Tk()
    app=Stage2Viewer(root)
    open_job(app,path,a.domain,a.scenario,a.job)
    root.mainloop()


if __name__=='__main__':
    main()
