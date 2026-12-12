# Daily Jobcoro reel run (for Claude)

Goal: every day, per connected Instagram page, 6 DIFFERENT openings: 3 as reels (09:00, 13:30,
19:00 IST) and 3 others in 1 swipe post (16:00 IST), all scheduled in Buffer. Keep the run lean.

Buffer organization: "My organization" (id 6b16fac4cb5b13b5549c511f), timezone Asia/Kolkata.
Page -> Buffer channel ids: tools/channels.json. Page styles/categories: tools/pages.json.

## Hand-posting batches (from 13 Dec 2026) - THIS IS THE CURRENT DAILY FLOW
4 runs a day (~07:15, 11:15, 15:15, 19:15 IST). Batch N = 1,2,3,4 by IST hour (before 10 = 1, before 14 = 2,
before 18 = 3, else 4). Each run: 1 new verified job per page in tools/channels.json (up to 10), never a job already in
reels/posted.txt (so all 4 batches of a day are different jobs). Write reels/DATE/jobs-bN.json, run
`python3 tools/batch.py DATE N`, append to posted.txt, commit + push, then send each reel to the user:
SendUserFile(video, display attach, status proactive) and right after it SendUserMessage with the page name and the
caption in a code block. Nothing is scheduled in Buffer. If reels/DATE/batch-N.json already exists, stop.

## Format (changed 12 Dec 2026)
Reels are poster-style (tools/poster.py): one readable screen with company, role, eligibility, location,
salary/last date and a big 'Comment JOB' box. Prefer MASS jobs first: walk-ins, BPO/customer support,
'any graduate', big vacancy counts, salary shown. Quality over count: a page may get fewer posts than the target
when there are not enough verified-open jobs. Never post a job whose page says closed, filled or expired.

## Steps

1. Attach and clone this repo with push access (add_repo praneethmusalagari-oss/jobcoro-social,
   access push), shallow clone to /home/claude/jobcoro-social. `pip install pillow numpy
   --break-system-packages` if missing; ffmpeg must exist.
2. Today's date in IST = DATE (YYYY-MM-DD). If reels/DATE/posts.json already exists, today is already done: stop and report "already scheduled".
3. Find fresh fresher jobs. Target = 6 jobs x every page in tools/channels.json (10 pages = 60 jobs).
   Get 3 for every page first, then the other 3. Quality beats count: never lower the rules below to reach 6.
   - WebFetch https://freshershunt.in/off-campus-drive-jobs/ and ask for every job with
     company, role, location, experience/batch, salary, last date and the official apply link.
   - Then keep searching until every page has 6 jobs (up to ~30 more WebSearch/WebFetch calls), one search per
     thin page, e.g. "BPO non voice freshers hiring <month year>", "work from home freshers hiring <month year>",
     "graduate engineer trainee mechanical freshers <month year>", "freshers hiring site:careers.<company>.com".
     Other good lists: freshersnow / fresherslive / company careers pages (Accenture, TCS, Infosys, Wipro, Cognizant,
     Capgemini, Deloitte, EY, KPMG, EXL, Genpact, Concentrix, Amazon, Flipkart).
   - Pages also cover: workfromhome.jobs.in = remote/WFH roles; engineering.fresherjobs = core engineering
     (mech/civil/electrical/electronics); firstjob.alerts = any entry-level role.
   - Only WebFetch URLs that a WebSearch or an earlier fetch of a search result returned; other URLs can
     wait on a permission prompt that nobody answers.
   - TIME BOX: stop looking for new jobs at 08:00 IST so the 09:00 reels are never late.
   - If a page still has fewer than 6, fill openings 4-6 from that page's own jobs.json of the last 4 days:
     not one of today's 3, link re-checked and still open, last date not passed. Add "repeat": true.
     This is the only allowed exception to the posted.txt rule. Never repeat as openings 1-3.
     Report how many new and how many repeated openings each short page got.
   - Only use jobs that have an official company careers/ATS link and are 0-2 years / fresher.
   - CHECK EVERY APPLY LINK before using it: WebFetch it and skip the job if the page says it doesn't exist,
     is no longer available, is closed, or shows only a generic careers page. Prefer jobs posted in the last 3 days.
   - Skip anything already in reels/posted.txt (company + role).
4. Assign up to 6 jobs to each page in tools/channels.json, matching the page topic:
   itfresher.jobs = software/IT; offcampus.jobs.india = off-campus drives / big brands;
   fresherjobs.daily = any; freshers.hiringnow = any; graduatejobs.hub = graduate / management
   trainee / finance; nonit.fresherjobs = accounts, HR, sales, ops; bpo.fresherjobs = BPO,
   support, backend ops, service desk. Never put the same job on two pages.
   Keep text short: role <= 40 chars, eligibility <= 45 chars. Do not invent salary or dates.
5. Write reels/DATE/jobs.json (list of {page, company, role, location, eligibility,
   salary?, last_date?, badge?, repeat?, apply}). For each page, list order matters: first 3 = reels (newest,
   strongest), next 3 = swipe post. Use badge "CLOSING SOON" if last date is within 3 days.
6. Run `python3 tools/daily.py DATE` from the repo root. It renders the reels and swipe slides (one theme per
   page, tools/themes.py; music tools/beds.py), and writes reels/DATE/posts.json.
6b. Run `python3 tools/build_pages.py` (updates the per-page 'Today's jobs' pages in docs/ with official apply links).
7. Append "DATE | page | company | role | apply" lines to reels/posted.txt (skip entries marked repeat).
   Delete reel folders older than 14 days (keep jobs.json/posts.json files).
   Commit as "Jobcoro Social <praneethmusalagari@gmail.com>" and push to main.
8. For every entry in posts.json with a channelId, upload its media first: Buffer upload_asset
   (organizationId, url) for the entry's "video", or for each URL in "images". Then create_post with
   channelId, schedulingType automatic, mode customScheduled, dueAt, text, and:
   - type reel: assets [{video: {id}}], metadata {instagram: {type: reel, shouldShareToFeed: true}}
   - type carousel: assets [{image: {id}}, ...] in the listed order, metadata {instagram: {type: post, shouldShareToFeed: true}}
   If dueAt is already past, use mode addToQueue instead. Schedule the reels first, then the swipe posts.
9. Finish with a 3-line summary: how many reels and swipe posts scheduled, any page skipped, any error.
