# Jaw harp backing tracks with ACE-Step on a serverless GPU

Homework 1 of [Production AI Agents for Generative Media](https://datatalksclub.github.io/docs/courses/production-ai-agents-generative-media/getting-started/) (DataTalks.Club): generate 10 media assets in one GPU run and work out their cost.

## Idea

I build a jaw harp you play by moving your phone: the sound is computed in the browser, and tilting or shaking the phone changes it the way a player's mouth does. To make it fun to play, you need music to jam over. A jaw harp keeps humming one low note, so the backing has to be in the same key, or it sounds off. I analysed 30 of my favourite jaw harp tracks, picked out what they share (a steady groove, nothing that drowns out the harp, a track that builds in parts) and generated 10 backing tracks in different styles, from trance to bluegrass.

## Run

- Model: [ACE-Step 1.5](https://github.com/ace-step/ACE-Step-1.5), turbo checkpoint plus the 1.7B planner LM (`thinking: true`).
- Where: Nebius Serverless AI Endpoint from the [cookbook template](https://github.com/nebius/serverless-ai-cookbook/blob/main/templates/endpoint-ace-step-1-5/README.md), one H100, preemptible, eu-north1.
- What: 10 instrumental tracks, 90 s each, in D, one prompt and section layout per style ([`v2.json`](v2.json)).

```bash
nebius ai endpoint create --name acestep-hw1-v2pt \
  --image cr.eu-north1.nebius.cloud/e00gw2b7v3pxetvpy7/acestep-serve:d315ae1 \
  --public --auth token --token "$TOKEN" \
  --platform gpu-h100-sxm --preset 1gpu-16vcpu-200gb \
  --preemptible --follows-spot-price \
  --container-port 8000 --shm-size 16Gi --disk-size 500Gi \
  --env ACESTEP_INIT_LLM=true --env ACESTEP_LM_MODEL_PATH=acestep-5Hz-lm-1.7B --env ACESTEP_LM_BACKEND=pt

ENDPOINT_URL=http://<ip>:8000 TOKEN=$TOKEN CREATED_AT=<endpoint created_at, unix> python generate.py v2.json
```

`generate.py` waits until the endpoint answers, generates the tracks one after another, and writes the timings to `metrics-v2.json`.

The planner crashes on start with the default vLLM backend (`acestep-api exited early with code -11`); `ACESTEP_LM_BACKEND=pt` (plain PyTorch) works.

## Cost

Spot price for an H100 in eu-north1 at the time of the run: $0.79 per hour.

| | Seconds | USD |
|---|---:|---:|
| Fixed per run F: create → model ready | 294.3 | 0.0646 |
| Per track c: median generation of a 90 s track | 29.22 | 0.0064 |

Cost per track = F / N + c: **$0.071** at N = 1, **$0.013** at N = 10, **$0.0065** at N = 1000.

Not counted: the 500 GB disk, idle time before deleting the endpoint, a failed first start, and the warm-up of the first track.

## First attempt

`metrics-v1.json` is the first run: 30 s tracks in C, short tag prompts, no planner. It was fast (2.99 s per track, 267 s to start) but the tracks sounded too simple. Comparing them with the 30 reference tracks showed why: 86% of their energy sat below 150 Hz (references: 29%) and their loudness swung by 38 dB (references: 14 dB). The second run fixed the key, added sections and the planner, and asked for a groove without drones on the harp's note.
