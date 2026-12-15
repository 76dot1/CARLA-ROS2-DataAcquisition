"""Offline saved-region/saved-witness replay. No CARLA or model execution."""
import json
import time
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.m3_image_region import extract,minimum_width,projected_box
from autonomy.m3_image_observation import OFFSETS,quality,image_loss,score_pose,choose,archived_poses,write_json,source_observation
from analyze_m3_urban_static import camera_matrix,config

OUT=Path('results/m3/urban-image-observation-20261001')
CORE={('straight',6017,'front'),('entry',6927,'left'),('middle',7855,'left'),('difficult',8790,'left')}


def run():
    import numpy as np
    from PIL import Image,ImageDraw
    OUT.mkdir(exist_ok=False)
    write_json(OUT/'plan.json',dict(seed_offsets_px=OFFSETS,tie=.05,score='mean residual/.15 + quality * mean over 5 seeds and 8 nuisance cases of (missed mask fraction + median side edge error / donor width)/2',
        nuisance='same feasible minimum/2.2 width,1.2/2.2 height,-.15/.15 ground endpoints; equal average; not probability',
        budget='all archived per-support extrema only; no pose generation; <=128 archived poses per candidate; incomplete if exceeded',
        official_valid_intervals=0,official_confirmed_selection=0,control_valid=False,gt_input=False))
    pose_rows=json.loads(Path('results/m3/urban-common-pose-full-20261001/records.json').read_text())
    region_rows=json.loads(Path('results/m3/urban-image-probe-full-20261001/records.json').read_text())
    region_map={(r['setup'],r['frame'],r['direction']):r for r in region_rows}
    raw=Path('results/m3/m3urban-20261001-split-static-02');records=[]
    # Four development examples first, then the fixed remaining sixteen once.
    rows=sorted(pose_rows,key=lambda r:((r['setup'],r['frame'],r['direction']) not in CORE))
    for row in rows:
        setup,frame,direction=row['setup'],row['frame'],row['direction'];key=(setup,frame,direction)
        prior=region_map[key];base=Path(prior.get('artifact_directory','results/m3/urban-image-probe-20261001'))
        rgb=np.asarray(Image.open(base/f'{setup}-{frame}-{direction}-original.png').convert('RGB'))
        folder=raw/setup;tick=next(t for t in map(json.loads,(folder/'ticks.jsonl').read_text().splitlines()) if t['frame']==frame)
        ego=tick['sensor_estimate']['ego'];pose=dict(position=[ego['position'][k] for k in ('x_m','y_m','z_m')],yaw_rad=ego['yaw_rad'])
        cam=config(json.loads((folder/'sensor-configs.json').read_text())[direction][0]);matrix=np.array(camera_matrix(pose,cam.mounting))
        cache={};result=[];timing=dict(mask_s=0.,scoring_s=0.,artifact_io_s=0.)
        for candidate,old in zip(row['candidates'],prior['candidates']):
            assert candidate['index']==old['index']
            context=old['context'];ck=(context['donor_index'],tuple(context['roi']))
            if ck not in cache:
                start=time.perf_counter();masks=[np.asarray(Image.open(base/old['region']['mask_file']))>0];meta=[old['region']]
                for offset in OFFSETS[1:]:
                    try:m,_,info=extract(rgb,context,offset)
                    except ValueError as exc:
                        m=np.zeros(rgb.shape[:2],bool);info=dict(status='EXTRACTION_FAILURE',roi_fraction=0.,error=str(exc))
                    masks.append(m);meta.append(info)
                q=quality(masks,meta,context);timing['mask_s']+=time.perf_counter()-start
                cache[ck]=(masks,q)
                start=time.perf_counter()
                for i,m in enumerate(masks):Image.fromarray((m*255).astype(np.uint8)).save(OUT/f'{setup}-{frame}-{direction}-d{ck[0]}-seed{i}.png')
                timing['artifact_io_s']+=time.perf_counter()-start
            masks,q=cache[ck];start=time.perf_counter();poses=archived_poses(candidate['search']);hyps=[]
            for pi,p in enumerate(poses[:128]):
                width=minimum_width(p)
                if width is None:continue
                variants=[[] for _ in masks]
                for w in (max(.001,width),2.2):
                    for h in (1.2,2.2):
                        for z in (-.15,.15):
                            box,_=projected_box(p,w,h,z,matrix,cam.spec)
                            for i,m in enumerate(masks):variants[i].append(image_loss(m,box,context['donor_bbox'][2]-context['donor_bbox'][0]))
                hyps.append(score_pose(f'c{candidate["index"]}:p{pi}',p,variants,q['image_weight']))
            off=choose(hyps,'radar_score');on=choose(hyps,'image_score');sensitivity=[]
            for i in range(5):
                sensitivity.append(choose([dict(h,seed_score=h['seed_scores'][i]) for h in hyps],'seed_score'))
            result.append(dict(index=candidate['index'],bbox=candidate['bbox'],identity=candidate['identity'],point_ids=candidate['point_ids'],
                original_reason=candidate['original_reason'],quality=q,hypotheses=hyps,image_off=off,image_on=on,seed_choices=sensitivity,
                archive_pose_count=len(poses),evaluated_pose_count=len(hyps),unassessed_archived=max(0,len(poses)-128),
                grid_feasible_count=candidate['search']['feasible_poses'],all_feasible_poses_saved=False,
                original_numerical_range=candidate['search']['numerical_range_m'],unsearched_continuous=True,unsearched_subsets=True,
                source_pose_generation_s=candidate['search']['elapsed_s'],control_valid=False))
            timing['scoring_s']+=time.perf_counter()-start
            # Only archived representative overlays; no mask or bbox truth claims.
            if hyps:
                start=time.perf_counter();top=next(h for h in hyps if h['id']==on['hypothesis_id']);im=Image.fromarray(rgb.copy());draw=ImageDraw.Draw(im)
                _,poly=projected_box(top['pose'],2.2,2.2,-.15,matrix,cam.spec)
                if poly:draw.line(poly+[poly[0]],fill='cyan',width=2)
                draw.text((8,8),f'archive representative c{candidate["index"]} gap={top["gap_m"]:.3f} / control INVALID',fill='red')
                im.save(OUT/f'{setup}-{frame}-{direction}-c{candidate["index"]}-representative.png');timing['artifact_io_s']+=time.perf_counter()-start
        # Donors are never votes; retain ALL candidate alternatives and unsupported candidates.
        source=dict(setup=setup,frame=frame,direction=direction,candidates=result,unique_donors=len(cache),timing=timing,
            target_identity_status='UNRESOLVED',candidate_fusion=False,control_valid=False,
            observation=source_observation(result))
        start=time.perf_counter();write_json(OUT/f'{setup}-{frame}-{direction}-observations.json',source);timing['artifact_io_s']+=time.perf_counter()-start
        records.append(source);print(setup,frame,direction,len(result),flush=True)
    # Durable sensor-only output BEFORE separate GT evaluation below.
    write_json(OUT/'observations.json',records)
    evaluate(records,pose_rows)


def evaluate(records,pose_rows):
    refs={(r['setup'],r['frame'],r['direction']):{c['index']:c.get('evaluation',{}) for c in r['candidates']} for r in pose_rows}
    evaluation=[]
    for r in records:
        for c in r['candidates']:
            if not c['hypotheses']:continue
            e=refs[(r['setup'],r['frame'],r['direction'])][c['index']];ref=e.get('reference_m')
            entry=dict(setup=r['setup'],frame=r['frame'],direction=r['direction'],candidate=c['index'],evaluation_only=e)
            for mode in ('image_off','image_on'):
                o=c[mode];v=o.get('gap_m');representative=o.get('representative_gap_m')
                entry[mode]=dict(status=o['status'],gap_m=v,representative_m=representative,
                    error_m=v-ref if v is not None and ref is not None else None,
                    representative_error_m=representative-ref if representative is not None and ref is not None else None)
            entry['seed_representatives_m']=[s.get('representative_gap_m') for s in c['seed_choices']]
            entry['quality']=c['quality'];entry['competitors']=c['image_on'].get('competitors',[])
            evaluation.append(entry)
    write_json(OUT/'evaluation.json',evaluation)

if __name__=='__main__':run()
