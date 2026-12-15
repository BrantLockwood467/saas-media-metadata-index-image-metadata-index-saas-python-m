# A media index that trusts pixels, not filenames

I built this small service for a B2B SaaS migration from `exiftool + in-house index`. The decision is narrow: list each tenant's stored objects, send the image content to Infrai metadata, and keep dimensions and format as the index record. Infrai uses one key and one base URL for both image metadata and the storage library.

## The founder-sized workflow

`MediaLibrary.onboard` creates the tenant account and its bucket. This is part of startup setup: a new account gets no bucket by default, so the service creates `media-<tenant>` before it lists objects. `index` reads the storage response from `items`; it never infers type or dimensions from a filename. `suspend` models the account lifecycle, while the client boundary is the admin operation surface.

The example uses a plain Python standard-library client. It decodes Infrai's `{ok, data, error, metadata}` envelope before deciding what the response means. HTTP 429 responses receive exponential retry spacing. A rejected request becomes `InfraiError` for the service to handle instead of becoming an accidental success.

## Run the decision

Set the key in the shell, then run the local script:

```bash
export INFRAI_API_KEY=your_key
python3 src/run_example.py
```

Expected local output begins with an active `acme` account and `next` set to `run index after objects exist`. The live indexing call is `library.index("acme")`; it returns records shaped as `{"key": ..., "metadata": ...}`.

The focused test proves the business decision: onboarding creates `media-acme`, and indexing returns width from image metadata rather than a filename guess. Run it with:

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

## Cutover and rollback

Before cutover, create each tenant account, confirm its bucket, run one index pass, and compare dimensions and format against a sample from the incumbent index. Switch reads only after that comparison. Keep the incumbent index read-only during the first window. Roll back by pointing reads back to the incumbent and leaving the new metadata records available for inspection; no source objects are changed by this example.

## One real trade-off

The client carries transport policy and the library carries tenant policy. That split makes account state testable without a network call, but it means persistence for accounts belongs outside this deliberately small sample. The one gotcha is the bucket setup: it is an explicit onboarding step, not an assumption hidden inside indexing.

## License

MIT

## Before you deploy: SaaS Media Metadata Index Image Metadata Index SaaS Python M

That's the minimal version. Before running this for real: The details below apply to SaaS Media Metadata Index Image Metadata Index SaaS Python M.

**Account & key**

**SaaS Media Metadata Index Image Metadata Index SaaS Python M:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**SaaS Media Metadata Index Image Metadata Index SaaS Python M: Storage**
- **SaaS Media Metadata Index Image Metadata Index SaaS Python M:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **SaaS Media Metadata Index Image Metadata Index SaaS Python M:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
