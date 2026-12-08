from fastapi import (
    APIRouter, HTTPException, Form, Request, Query, Depends, Body, UploadFile, File
)

from fastapi.responses import JSONResponse, StreamingResponse

from core import config
from functions import *


import cv2
import numpy as np
import os
import io
import math
import json


router = APIRouter(
    prefix="/annotation",
    tags=["annotation"],
    responses={404: {"description": "Not found"}}
)



streaming_active = True
current_cap = None

net = None
with open(os.path.join(config.DATA_DIR, 'coco.names'), 'r') as file:
    classes = file.read().splitlines()

def get_net():
    """Load YOLOv3 on first use. The weights are not shipped: run scripts/get_weights.sh."""
    global net
    if net is None:
        weights = os.path.join(config.DATA_DIR, 'yolov3.weights')
        if not os.path.exists(weights):
            raise HTTPException(status_code=503, detail="yolov3.weights missing; run scripts/get_weights.sh")
        net = cv2.dnn.readNet(weights, os.path.join(config.DATA_DIR, 'yolov3.cfg'))
    return net

def process_frame(img):
    net = get_net()
    height, width, _ = img.shape
    blob = cv2.dnn.blobFromImage(img, 1/255, (416, 416), (0,0,0), swapRB=True, crop=False)
    net.setInput(blob)
    output_layers_names = net.getUnconnectedOutLayersNames()
    layerOutputs = net.forward(output_layers_names)

    boxes = []
    confidences = []
    class_ids = []
    detected_objects = {}

    for output in layerOutputs:
        for detection in output:
            scores = detection[5:]
            class_id = np.argmax(scores)
            confidence = scores[class_id]
            if confidence > 0.5:
                center_x = int(detection[0]*width)
                center_y = int(detection[1]*height)
                w = int(detection[2]*width)
                h = int(detection[3]*height)
                x = int(center_x - w/2)
                y = int(center_y - h/2)
                boxes.append([x, y, w, h])
                confidences.append(float(confidence))
                class_ids.append(class_id)
                
                obj_name = classes[class_id]
                if obj_name in detected_objects:
                    detected_objects[obj_name]['count'] += 1
                    detected_objects[obj_name]['confidences'].append(float(confidence))
                else:
                    detected_objects[obj_name] = {'count': 1, 'confidences': [float(confidence)]}

    indexes = cv2.dnn.NMSBoxes(boxes, confidences, 0.5, 0.4)
    font = cv2.FONT_HERSHEY_PLAIN
    colors = np.random.uniform(0, 255, size=(len(boxes), 3))

    if len(indexes) > 0:
        for i in indexes.flatten():
            x, y, w, h = boxes[i]
            label = str(classes[class_ids[i]])
            confidence = str(round(confidences[i], 2))
            color = colors[i]
            cv2.rectangle(img, (x,y), (x+w, y+h), color, 2)
            cv2.putText(img, label + " " + confidence, (x, y+20), font, 2, (255, 255, 255), 2)

    detection_info = {
        "objects": {
            obj: {
                "count": data["count"],
                "average_confidence": round(sum(data["confidences"]) / len(data["confidences"]), 2),
                "confidences": [round(conf, 2) for conf in data["confidences"]]
            } for obj, data in detected_objects.items()
        },
        "total_objects": sum(data["count"] for data in detected_objects.values())
    }

    ret, buffer = cv2.imencode('.jpg', img)
    frame_bytes = buffer.tobytes()

    return frame_bytes, detection_info

def generate_frames(video_path):
    global streaming_active, current_cap
    try:
        current_cap = cv2.VideoCapture(video_path)
        if not current_cap.isOpened():
            raise ValueError(f"Could not open video file: {video_path}")

        while current_cap.isOpened() and streaming_active:
            try:
                ret, frame = current_cap.read()
                if not ret:
                    break
                
                frame_bytes, detection_info = process_frame(frame)
                detection_json = json.dumps(detection_info)
                
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n'
                       b'Detection-Info: ' + detection_json.encode() + b'\r\n\r\n'
                       + frame_bytes + b'\r\n')
            except Exception as e:
                continue 

        # Normal cleanup
        current_cap.release()
        current_cap = None
        if os.path.exists(video_path):
            os.remove(video_path)
        streaming_active = True

    except Exception:
        if current_cap is not None:
            current_cap.release()
            current_cap = None
        if os.path.exists(video_path):
            os.remove(video_path)
        streaming_active = True
        return



@router.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    temp_path = os.path.join(config.DATA_DIR, f"temp_{file.filename}")
    with open(temp_path, "wb") as buffer:
        buffer.write(await file.read())

    return JSONResponse(content={
        "filename": f"temp_{file.filename}",
        "file_size": convert_file_size(file.size),
    })


@router.get("/stream")
async def stream_video(filename: str):
    global streaming_active
    streaming_active = True  # Ensure it starts active
    video_path = os.path.join(config.DATA_DIR, filename)
    if not os.path.exists(video_path):
        return JSONResponse(status_code=404, content={"message": "Video not found"})
    
    return StreamingResponse(generate_frames(video_path), 
                            media_type="multipart/x-mixed-replace; boundary=frame")

@router.post("/stop-stream")
async def stop_stream():
    global streaming_active, current_cap
    if not streaming_active and current_cap is None:
        return JSONResponse(content={"message": "No active stream to stop"})
    
    streaming_active = False  # Signal the stream to stop
    if current_cap is not None:
        current_cap.release()  # Release the VideoCapture object
        current_cap = None
    return JSONResponse(content={"message": "Stream stopped"})