"""Bounded same-frame metadata join; never relabel delayed RGB as current state."""
from collections import OrderedDict


class SignalFrameHistory:
 def __init__(self,capacity=64):
  self.capacity=capacity;self.frames=OrderedDict();self.seen=set();self.evicted_without_rgb=[]

 def add(self,frame,timestamp,**metadata):
  if frame in self.frames:raise ValueError('Duplicate simulation frame')
  self.frames[frame]=dict(frame=frame,timestamp=timestamp,**metadata)
  while len(self.frames)>self.capacity:
   old,_=self.frames.popitem(last=False)
   if old not in self.seen:self.evicted_without_rgb.append(old)
   self.seen.discard(old)

 def join(self,image):
  frame=image['frame']
  if frame not in self.frames:raise ValueError('RGB_FRAME_ALIGNMENT: source frame outside bounded history')
  if frame in self.seen:raise ValueError('RGB_FRAME_ALIGNMENT: duplicate image')
  item=self.frames[frame]
  if image['timestamp']!=item['timestamp']:raise ValueError('RGB_FRAME_ALIGNMENT: timestamp mismatch')
  if len(image['raw'])!=1280*720*4:raise ValueError('RGB_PAYLOAD_INVALID')
  self.seen.add(frame)
  return item
