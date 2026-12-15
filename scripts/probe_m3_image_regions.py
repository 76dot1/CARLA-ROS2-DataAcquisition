"""One automatic region method, fixed four stored RGB sources, no inference."""
import json
import time
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.m3_image_region import roi_for,extract,minimum_width,projected_box,containment_score
from analyze_m3_urban_static import camera_matrix,config


def run(output='results/m3/urban-image-probe-20261001',extend=None):
    import numpy as np
    from PIL import Image,ImageDraw
    from scipy import ndimage as ndi
    root=Path('results/m3/m3urban-20261001-split-static-02');out=Path(output)
    if extend:out.mkdir(exist_ok=False)
    poses=json.loads(Path('results/m3/urban-common-pose-full-20261001/records.json').read_text())
    targets={('straight',6017,'front'),('entry',6927,'left'),('middle',7855,'left'),('difficult',8790,'left')}
    plan=dict(method='scipy.ndimage.watershed_ift RGB Sobel gradient',roi='largest >=90% containing eligible bbox + max(8px,15%) margin',
        foreground='automatic center 5% ellipse',background='two pixel ROI border',radar_seeds=False,
        heights_m=[1.2,2.2],ground_offsets_m=[-.15,.15],widths='witness feasible minimum and 2.2 maximum',
        geometry_scope='new diagnostic sedan height and road-plane assumptions, NOT measured; yaw-only pose',
        scores='observed mask coverage by projected volume; NOT silhouette IoU; no hard rejection')
    with (out/'plan.json').open('x') as f:json.dump(plan,f,indent=2)
    records=json.loads((Path(extend)/'records.json').read_text()) if extend else []
    for row in poses:
        setup,frame,direction=row['setup'],row['frame'],row['direction']
        if ((setup,frame,direction) in targets)==bool(extend):continue
        original_path=out/f'{setup}-{frame}-{direction}-original.png'
        if not original_path.exists():
            images=root/setup/direction/'images'
            entry=next(x for x in map(json.loads,(images/'inventory.jsonl').read_text().splitlines()) if x['frame']==frame)
            bgra=np.frombuffer((images/entry['file']).read_bytes(),np.uint8).reshape(720,1280,4)
            Image.fromarray(bgra[:,:,[2,1,0]].copy()).save(original_path)
        rgb=np.asarray(Image.open(original_path).convert('RGB'))
        folder=root/setup;tick=next(t for t in map(json.loads,(folder/'ticks.jsonl').read_text().splitlines()) if t['frame']==frame)
        ego=tick['sensor_estimate']['ego'];pose=dict(position=[ego['position'][k] for k in ('x_m','y_m','z_m')],yaw_rad=ego['yaw_rad'])
        cam=config(json.loads((folder/'sensor-configs.json').read_text())[direction][0]);matrix=np.array(camera_matrix(pose,cam.mounting))
        cache={};results=[]
        for candidate in row['candidates']:
            start=time.perf_counter();context=roi_for(candidate,row['candidates'],1280,720);roi_time=time.perf_counter()-start
            key=tuple(context['roi']);reused=key in cache
            if not reused:
                mask,boundary,metadata=extract(rgb,context);cache[key]=(mask,boundary,metadata)
                name=f'{setup}-{frame}-{direction}-donor{context["donor_index"]}'
                Image.fromarray((mask*255).astype(np.uint8)).save(out/f'{name}-mask.png')
                display=rgb.copy();display[mask]=(display[mask]*.5+np.array([0,255,0])*.5).astype(np.uint8);display[boundary]=[255,0,255]
                im=Image.fromarray(display);draw=ImageDraw.Draw(im);draw.rectangle(context['roi'],outline='yellow',width=2)
                draw.text((10,10),'AUTO watershed region, NOT truth / rear NOT_IDENTIFIED',fill='red');im.save(out/f'{name}-region.png')
                metadata['mask_file']=f'{name}-mask.png';metadata['overlay_file']=f'{name}-region.png'
            mask,boundary,metadata=cache[key]
            evaluation_start=time.perf_counter();hypotheses=[]
            for wi,w in enumerate(candidate['search'].get('extremes',[])):
                min_w=minimum_width(w);variants=[]
                if min_w is None:continue
                for width in (max(min_w,.001),2.2):
                    for height in plan['heights_m']:
                        for ground in plan['ground_offsets_m']:
                            volume,poly=projected_box(w,width,height,ground,matrix,cam.spec)
                            score=containment_score(mask,volume)
                            variants.append(dict(width_m=width,height_m=height,ground_z_m=ground,score=score))
                            if width==2.2 and height==2.2 and ground==-.15:
                                im=Image.fromarray(rgb.copy());d=ImageDraw.Draw(im)
                                ys,xs=np.where(boundary)
                                for x,y in zip(xs,ys):d.point((int(x),int(y)),fill='lime')
                                if poly:d.line(poly+[poly[0]],fill='magenta' if wi==0 else 'cyan',width=3)
                                d.text((10,10),f'candidate {candidate["index"]} gap {w["rear_gap_m"]:.3f}m / volume upper diagnostic, NOT silhouette',fill='red')
                                im.save(out/f'{setup}-{frame}-c{candidate["index"]}-pose{wi}.png')
                hypotheses.append(dict(witness_index=wi,gap_m=w['rear_gap_m'],variants=variants,
                    coverage_range=[min(v['score']['coverage'] for v in variants if v['score']['coverage'] is not None),max(v['score']['coverage'] for v in variants if v['score']['coverage'] is not None)]))
            results.append(dict(index=candidate['index'],bbox=candidate['bbox'],source_identity=candidate['identity'],point_ids=candidate['point_ids'],context=context,region=metadata,reused_roi=reused,
                hypotheses=hypotheses,old_numerical_range=candidate['search']['numerical_range_m'],gap_range_changed=False,
                roi_s=roi_time,evaluation_s=time.perf_counter()-evaluation_start,evaluation_includes_overlay_io=True,mask_rear='REAR_NOT_IDENTIFIED'))
        records.append(dict(setup=setup,frame=frame,direction=direction,candidates=results,unique_region_count=len(cache),artifact_directory=str(out)))
        print(setup,len(results),len(cache),flush=True)
    with (out/'records.json').open('x') as f:json.dump(records,f,indent=2,allow_nan=False)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--out',default='results/m3/urban-image-probe-20261001');p.add_argument('--extend');a=p.parse_args();run(a.out,a.extend)
