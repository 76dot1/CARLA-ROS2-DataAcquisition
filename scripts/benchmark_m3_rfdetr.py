"""Explicit offline RF-DETR Nano benchmark. No CARLA, dataset or training.

Run only in the isolated inference venv, with a pre-downloaded verified Nano
weight. Core unit tests never import this script's optional dependencies.
All 22 stored frames and repeat counts are fixed in the pre-inference plan.
"""
from pathlib import Path
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from enum import Enum
import hashlib
import json
import os
import statistics
import subprocess
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))


def json_default(value):
    if isinstance(value,Enum):return value.value
    raise TypeError(type(value).__name__)


def save(path,value):
    with path.open('x',encoding='utf-8') as f:
        json.dump(value,f,indent=2,default=json_default,allow_nan=False)


def stats(values):
    values=sorted(values)
    def pct(p):
        index=(len(values)-1)*p
        lo=int(index);hi=min(lo+1,len(values)-1)
        return values[lo]+(values[hi]-values[lo])*(index-lo)
    return dict(count=len(values),mean_ms=statistics.mean(values),p50_ms=pct(.5),
                p95_ms=pct(.95),max_ms=max(values),min_ms=min(values))


def run(out):
    # Disable any hidden model fetch, not just the common Hugging Face paths.
    os.environ['HF_HUB_OFFLINE']='1'
    os.environ['TRANSFORMERS_OFFLINE']='1'
    def audit(event,args):
        if event=='socket.connect':raise RuntimeError('NETWORK_FORBIDDEN_DURING_OFFLINE_BENCHMARK')
    sys.addaudithook(audit)
    result=dict(status='FAIL',started_utc=datetime.now(timezone.utc).isoformat(),
                actual_carla_runs=0,accuracy='NOT_VERIFIED',inference_exceptions=0)
    try:
        plan=json.loads((out/'plan.json').read_text())
        weight=json.loads((out/'weight.json').read_text())
        assert plan['model']=='RFDETRNano'
        wp=Path(weight['file'])
        assert wp.stat().st_size==weight['bytes']
        assert hashlib.sha256(wp.read_bytes()).hexdigest()==weight['sha256']
        import importlib.metadata
        import numpy as np
        import torch
        import torchvision
        from PIL import Image,ImageDraw
        from rfdetr import RFDETRNano
        from rfdetr.assets.coco_classes import COCO_CLASSES
        from autonomy.m3_raw import FrontRgbPacket,FrontSensorConfig,RgbSpec,SensorMount
        from autonomy.m3_rfdetr import RFDetrVehicleBackend
        from autonomy.m3_vehicle_detection import DetectorMetadata,CandidatePolicy,detect_candidates
        from autonomy.sensor_contract import SimulationClock
        from autonomy.types import Source,Stamp
        assert importlib.metadata.version('rfdetr')=='1.10.1'
        assert torch.cuda.is_available(),'CUDA unavailable; CPU fallback forbidden'
        torch.cuda.init()
        def mem():
            return dict(allocated_bytes=torch.cuda.memory_allocated(),reserved_bytes=torch.cuda.memory_reserved(),
                peak_allocated_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved())
        def smi(label):
            r=subprocess.run(['nvidia-smi'],capture_output=True,text=True)
            (out/(label+'.log')).write_text(r.stdout+r.stderr,encoding='utf-8')
        smi('nvidia-before-model')
        result['environment']=dict(python=sys.version,torch=torch.__version__,torchvision=torchvision.__version__,
            rfdetr=importlib.metadata.version('rfdetr'),transformers=importlib.metadata.version('transformers'),
            cuda_runtime=torch.version.cuda,cudnn=torch.backends.cudnn.version(),
            gpu=torch.cuda.get_device_name(0),total_vram_bytes=torch.cuda.get_device_properties(0).total_memory)
        result['memory_before_load']=mem()
        start=time.perf_counter()
        model=RFDETRNano(pretrain_weights=str(wp),device='cuda',resolution=384)
        cpu_load=time.perf_counter()-start
        assert next(model.model.model.parameters()).device.type=='cpu'
        start=time.perf_counter()
        model.model.model.to('cuda').eval()
        torch.cuda.synchronize()
        transfer=time.perf_counter()-start
        assert all(p.device.type=='cuda' for p in model.model.model.parameters())
        assert not model.model.model.training
        result['load']=dict(cpu_instantiate_weight_load_s=cpu_load,cuda_transfer_s=transfer,
            total_s=cpu_load+transfer,device=str(next(model.model.model.parameters()).device),
            parameter_dtype=str(next(model.model.model.parameters()).dtype),
            parameters=sum(p.numel() for p in model.model.model.parameters()),
            training=model.model.model.training,precision=torch.get_float32_matmul_precision(),
            config=model.model_config.model_dump(mode='json'))
        result['memory_after_load']=mem();smi('nvidia-after-model')
        save(out/'model-load.json',dict(environment=result['environment'],load=result['load'],
            memory_before=result['memory_before_load'],memory_after=result['memory_after_load']))
        assert {k:COCO_CLASSES[k] for k in (3,4,6,8)}=={3:'car',4:'motorcycle',6:'bus',8:'truck'}
        result['class_mapping']={str(k):COCO_CLASSES[k] for k in (3,4,6,8)}
        result['classes_source']='installed rfdetr.assets.coco_classes.COCO_CLASSES (sparse COCO IDs)'
        shape_records=[];post_records=[]
        def on_forward(module,args):
            x=args[0];x=x.tensors if hasattr(x,'tensors') else x
            if not shape_records:shape_records.append(dict(shape=list(x.shape),device=str(x.device),
                dtype=str(x.dtype),inference_mode=torch.is_inference_mode_enabled()))
        hook=model.model.model.register_forward_pre_hook(on_forward)
        def on_post(module,args,kwargs):
            if not post_records:post_records.append(kwargs['target_sizes'].detach().cpu().tolist())
        phook=model.model.postprocess.register_forward_pre_hook(on_post,with_kwargs=True)
        folder=ROOT/'results/m3/m3b2b-20260922-front-empty-geometry-03/front'
        cfg=next(s['config'] for s in json.loads((folder/'config.json').read_text())['sensors'] if s['kind']=='rgb')
        config=FrontSensorConfig(cfg['reference'],cfg['sensor_id'],cfg['sensor_type'],cfg['parent_ego_reference'],
            SensorMount(tuple(cfg['mounting']['translation_m']),tuple(cfg['mounting']['rotation_deg'])),
            cfg['requested_sensor_tick_s'],RgbSpec(**cfg['spec']))
        packets={p['stamp']['frame']:p for line in (folder/'packets.jsonl').read_text().splitlines()
                 if (p:=json.loads(line))['kind']=='rgb'}
        inventory=[json.loads(line) for line in (folder/'images/inventory.jsonl').read_text().splitlines()]
        assert len(inventory)==22 and plan['saved_inputs'].startswith('all 22')
        inputs=[]
        for item in inventory:
            p=packets[item['frame']];raw=(folder/'images'/item['file']).read_bytes()
            assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256']
            stamp=Stamp(Source(p['stamp']['source']),p['stamp']['timestamp_s'],p['stamp']['frame'],p['stamp']['valid'])
            assert stamp.timestamp_s==item['timestamp_s']
            packet=FrontRgbPacket(p['sensor_id'],p['config_reference'],stamp,p['arrival_monotonic_ns']/1e9,
                p['width'],p['height'],p['horizontal_fov_deg'],p['encoding'],image_reference=item['file'])
            assert (packet.width,packet.height)==(1280,720)
            inputs.append((item,packet,raw))
        save(out/'input-manifest.json',inventory)
        meta=DetectorMetadata('rfdetr','RFDETRNano-384-fp32-eager','cuda:0','1.10.1',weight['sha256'])
        policy=CandidatePolicy('B3B1-collection-0.05-NOT-production',
            tuple((n,'VEHICLE') for n in plan['classes']),plan['collection_threshold'],'RGB',1280*720*4,300)
        latest={}
        def predict(image):
            array=np.frombuffer(image.pixels,dtype=np.uint8).reshape(image.origin.height,image.origin.width,3).copy()
            with torch.inference_mode():
                detected=model.predict(array,threshold=plan['collection_threshold'],include_source_image=False)
            torch.cuda.synchronize()
            latest['detected']=detected
            return detected
        backend=RFDetrVehicleBackend(predict,meta,COCO_CLASSES)
        durations=[];phase_records=[]
        def call(index,phase,record_image=False):
            item,packet,raw=inputs[index]
            def loader(ref):
                assert ref==item['file']
                return raw
            torch.cuda.synchronize();start=time.perf_counter()
            response=detect_candidates(packet,config,backend,policy,
                clock=SimulationClock(packet.stamp.timestamp_s,packet.stamp.frame),reference_loader=loader)
            torch.cuda.synchronize();elapsed=(time.perf_counter()-start)*1000
            raw_output=latest.get('detected')
            record=dict(phase=phase,frame=packet.stamp.frame,total_ms=elapsed,
                backend_ms=1000*response.diagnostics.processing_duration_s,
                status=response.status,failure_reason=response.failure_reason)
            phase_records.append(record)
            if response.status!='SUCCESS':
                save(out/'failed-output.json',dict(record=record,response=asdict(response),
                    raw_xyxy=raw_output.xyxy.tolist() if raw_output is not None else None,
                    raw_confidence=raw_output.confidence.tolist() if raw_output is not None else None,
                    raw_ids=raw_output.class_id.tolist() if raw_output is not None else None))
                raise RuntimeError('B3A conversion failure: '+str(response.failure_reason))
            assert response.origin.stamp==packet.stamp and response.origin.image_reference==item['file']
            assert all(c.origin==response.origin for c in response.candidates)
            assert all(list(shape)==[720,1280] for shape in raw_output.data['source_shape'])
            if record_image:
                save(out/'detections'/f'{packet.stamp.frame}.json',asdict(response))
                array=np.frombuffer(raw,dtype=np.uint8).reshape(720,1280,4)[:,:,[2,1,0]].copy()
                image=Image.fromarray(array);draw=ImageDraw.Draw(image)
                for d in response.raw_detections:
                    color='red' if d.raw_label in plan['classes'] else 'yellow'
                    draw.rectangle(d.bbox_xyxy_px,outline=color,width=2)
                    draw.text(d.bbox_xyxy_px[:2],f'{d.raw_class_id}:{d.raw_label} {d.confidence:.3f}',fill=color)
                image.thumbnail((960,540));image.save(out/'overlays'/f'{packet.stamp.frame}.png')
                durations.append(dict(frame=packet.stamp.frame,raw_count=response.diagnostics.raw_detection_count,
                    vehicles=len(response.candidates),nonvehicle=response.diagnostics.rejected_by_class,
                    confidences=[dict(id=d.raw_class_id,label=d.raw_label,confidence=d.confidence,
                                      bbox=list(d.bbox_xyxy_px)) for d in response.raw_detections]))
            return record
        (out/'detections').mkdir();(out/'overlays').mkdir()
        torch.cuda.reset_peak_memory_stats()
        result['first_inference']=call(0,'first')
        for _ in range(plan['warmup_count']):call(0,'warmup')
        for _ in range(plan['steady_same_image_count']):call(0,'steady_same')
        for repeat in range(plan['steady_all_images_passes']):
            for i in range(len(inputs)):call(i,'steady_images',record_image=repeat==0)
        hook.remove();phook.remove()
        assert shape_records[0]['shape']==[1,3,384,384]
        assert shape_records[0]['device'].startswith('cuda') and shape_records[0]['inference_mode']
        assert post_records==[[[720,1280]]]
        result['actual_model_input']=shape_records;result['postprocess_target_sizes']=post_records
        result['memory_inference']=mem();smi('nvidia-after-inference')
        result['timings']={phase:{kind:stats([r[kind] for r in phase_records if r['phase']==phase])
            for kind in ('total_ms','backend_ms')} for phase in ('warmup','steady_same','steady_images')}
        result['images']=durations
        result['image_count']=len(durations);result['model_calls']=len(phase_records)
        result['collection_threshold']=plan['collection_threshold'];result['production_threshold']=None
        save(out/'timings.json',phase_records)
        assert all(hashlib.sha256((folder/'images'/i['file']).read_bytes()).hexdigest()==i['sha256'] for i in inventory)
        result['input_hashes_unchanged']=True
        result['status']='PASS'
    except BaseException as exc:
        result['failure']=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        result['inference_exceptions']=1 if 'model_calls' not in result and 'first_inference' in result else 0
        print(traceback.format_exc(),flush=True)
    finally:
        result['finished_utc']=datetime.now(timezone.utc).isoformat()
        save(out/'benchmark-result.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('images','load')},default=json_default),flush=True)
    return 0 if result['status']=='PASS' else 1


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if (args.output/'benchmark-result.json').exists():raise SystemExit('Existing result; overwrite forbidden')
    raise SystemExit(run(args.output.resolve()))
