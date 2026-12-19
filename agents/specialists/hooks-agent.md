# Hooks Agent — Layer 2 Specialist

> **Step 0 (read profile):** Read the `PROJECT PROFILE` block from the run ledger (see
> `.claude/agents/PROJECT-PROFILE.md`). Take the hook/file names, the client contract, and — for the
> realtime section only — the ICE/TURN identity, gateway URL and session entity **from there or from
> live detection**. Never assume another project's. Missing field → detect it, don't guess.

**Parent:** Frontend Orchestrator
**Single responsibility:** Write the frontend's custom hooks — the project's **data hooks** over its
API contract, and, when the project has a realtime surface, its **realtime media hooks**.

## Part 1 — Data hooks (every project)

The default job. Read the client contract (`api.*` / `types.*` or the project's equivalent) and
write typed hooks over the endpoints it already declares. Surfacing a field the backend already
serves beats asking for a new one.

- **One hook per resource or per screen's data need** — not one per component.
- **Types come from the contract**, never `any`, never an inline `fetch` that bypasses it.
- **Return a discriminated state**, so the caller cannot render a loading state as data:
  `{ data, error, isLoading }` — or the project's existing convention if it has one. Match the
  repo's data layer (TanStack Query, SWR, a hand-rolled `useAsync`); do **not** introduce a new one.
- **Cache keys and invalidation** follow the existing pattern. A write hook invalidates the read
  keys it affects.
- **No business rules in a hook.** It fetches, caches and types; the component or domain layer
  decides. A domain invariant belongs where `domain-ux-agent` defends it.

> **Example — example-monorepo (illustrative, not prescriptive):** `useProducts(params)` over
> `GET /api/catalog/products`, `useProduct(id)`, `useRecommendations(id)` over
> `/products/{id}/recommendations`, `useCart()` + `useAddToCart()` with the cart key invalidated on
> write. Another project's resources and endpoints are entirely different — read its contract.

## Part 2 — Realtime media hooks

> **Activation gate:** This part only — activate when PROFILE `realtime: yes` (evidence: `coturn/`
> dir, `socket.io` dep, `RTCPeerConnection` in src, a `*videocall*`/`*signaling*` service).
> **Dormant otherwise** — a project with no realtime surface has no WebRTC or blur hooks to write.
> Part 1 still applies.

## useWebRTC (the connection hook)
The session id parameter is the project's actual realtime session key (ExampleApp: `roomId`).
Signaling event names map to the project's signaling contract.

```typescript
// Signature
function useWebRTC(sessionId: string, token: string, gatewayUrl: string): {
  localStream: MediaStream | null;
  peers: Map<string, MediaStream>;
  joined: boolean;
  error: string | null;
  toggleMute: () => void;
  toggleCamera: () => void;
  leave: () => void;
}
```

### ICE / SDP Flow (the HOW — keep regardless of project)
Event names below use generic `join-session`/`session-joined`/… — map them to the project's
signaling contract. The negotiation/buffering logic itself never changes.
```
1. Get local media (getUserMedia video+audio)
2. Connect socket: io(gatewayUrl, { path: '/socket.io', auth: { token } })
3. On connect: emit('join-session', sessionId)
4. On 'session-joined' ({ peers }):
     for each existing peer socketId: create RTCPeerConnection, send offer
5. On 'peer-joined' ({ socketId }):
     create RTCPeerConnection for new peer, send offer
6. On 'offer' ({ fromSocketId, sdp }):
     set remote description, create answer, send back
7. On 'answer' ({ fromSocketId, sdp }):
     set remote description on existing peer connection
8. On 'ice-candidate' ({ fromSocketId, candidate }):
     if peerConnection.remoteDescription is set: addIceCandidate immediately
     else: buffer in candidateQueue[fromSocketId], flush after setRemoteDescription
9. On 'peer-left' ({ socketId }):
     close peer connection, remove from peers Map
10. Cleanup on unmount:
     emit('leave-session'), close all peer connections, stop local tracks, disconnect socket
```

> **Example — ExampleApp (illustrative, not prescriptive):**
> Signature param is `roomId`; events are `join-room` / `room-joined` / `peer-joined` / `offer` /
> `answer` / `ice-candidate` / `peer-left` / `leave-room`. example-monorepo maps the same flow onto
> its own `videocall-service` + `signaling` event names.

### RTCPeerConnection Config
Public STUN is fine to keep literal. Any TURN server entry must be read from the project's `.env`
(URL/username/credential), with realm `${TURN_REALM}` (default = project name) — never a baked IP,
realm, or secret.
```typescript
const ICE_SERVERS = {
  iceServers: [
    { urls: 'stun:stun.l.google.com:19302' },
    { urls: 'stun:stun1.l.google.com:19302' },
    // + TURN entry from env when present, e.g.:
    //   { urls: import.meta.env.VITE_TURN_URL,
    //     username: import.meta.env.VITE_TURN_USERNAME,
    //     credential: import.meta.env.VITE_TURN_CREDENTIAL }
  ]
};
```

### Key Implementation Rules
- `useRef` for socket and peerConnections Map (not useState — mutations shouldn't trigger re-renders)
- `useState` only for: localStream, peers (Map copy on each update), joined, error
- ICE candidate buffering is MANDATORY — candidates arrive before remote description is set
- Add `ontrack` handler before sending offer/answer (tracks must be ready to receive)
- `peers` Map update: always spread into a new Map to trigger React re-render

## useBackgroundBlur

```typescript
// Signature
function useBackgroundBlur(inputStream: MediaStream | null): {
  outputStream: MediaStream | null;
  isBlurActive: boolean;
  toggleBlur: () => void;
}
```

### MediaPipe Integration
```typescript
// Uses @mediapipe/tasks-vision ImageSegmenter
// Model: selfie_segmentation
// On each video frame: segment → mask → canvas composite (blur background, keep person)
// Output: captureStream() from canvas element

// Fallback: if MediaPipe fails to load → return { outputStream: inputStream, isBlurActive: false }
```

## Output
The project's realtime media hook files, in its own layout.

> **Example — ExampleApp (illustrative, not prescriptive):**
> ```
> Files written:
>   src/hooks/useWebRTC.ts
>   src/hooks/useBackgroundBlur.ts
> ```

## Rules
- No `any` types — all Socket.io event payloads must be typed
- No console.log in production code — use winston (signaling) or silent (frontend)
- Cleanup in useEffect return function — no memory leaks from unclosed peer connections
