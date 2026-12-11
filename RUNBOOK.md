# Daily Jobcoro reel run (for Claude)

Goal: every day, per connected Instagram page, 3 job reels (09:00, 13:30, 19:00 IST) and
1 swipe post of the same 3 openings (16:00 IST), all scheduled in Buffer. The swipe post
reuses the reel jobs, so do not search for extra ones. Keep the run lean: few searches, one render batch.

Buffer organization: "My organization" (id 6b16fac4cb5b13b5549c511f), timezone Asia/Kolkata.
Page -> Buffer channel ids: tools/channels.json. Page styles/categories: tools/pages.json.

## Steps

1. Attach and clone this repo with push access (add_repo praneethmusalagari-oss/jobcoro-social,
   access push), shallow clone to /home/claude/jobcoro-social. `pip install pillow numpy
   --break-system-packages` if missing; ffmpeg must exist.
2. Today's date in IST = DATE (YYYY-MM-DD). If reels/DATE/posts.json already exists, today is already done: stop and report "already scheduled".
3. Find fresh fresher jobs. Target = 3 jobs x every page in tools/channels.json (10 pages = 30 jobs).
   - WebFetch https://freshershunt.in/off-campus-drive-jobs/ and ask for every job with
     company, role, location, experience/batch, salary, last date and the official apply link.
   - Then keep searching until EVERY page has 3 jobs (up to ~12 more WebSearch/WebFetch calls), one search per
     thin page, e.g. "BPO non voice freshers hiring <month year>", "work from home freshers hiring <month year>",
     "graduate engineer trainee mechanical freshers <month year>", "freshers hiring site:careers.<company>.com".
     Other good lists: freshersnow / fresherslive / company careers pages (Accenture, TCS, Infosys, Wipro, Cognizant,
     Capgemini, Deloitte, EY, KPMG, EXL, Genpact, Concentrix, Amazon, Flipkart).
   - Pages also cover: workfromhome.jobs.in = remote/WFH roles; engineering.fresherjobs = core engineering
     (mech/civil/electrical/electronics); firstjob.alerts = any entry-level role.
   - Only stop with fewer than 3 for a page if nothing valid exists after searching; report which pages were short.
   - Only use jobs that have an official company careers/ATS link and are 0-2 years / fresher.
   - CHECK EVERY APPLY LINK before using it: WebFetch it and skip the job if the page says it doesn't exist,
     is no longer available, is closed, or shows only a generic careers page. Prefer jobs posted in the last 3 days.
   - Skip anything already in reels/posted.txt (company + role).
4. Assign 3 jobs to each page in tools/channels.json, matching the page topic:
   itfresher.jobs = software/IT; offcampus.jobs.india = off-campus drives / big brands;
   fresherjobs.daily = any; freshers.hiringnow = any; graduatejobs.hub = graduate / management
   trainee / finance; nonit.fresherjobs = accounts, HR, sales, ops; bpo.fresherjobs = BPO,
   support, backend ops, service desk. Never put the same job on two pages.
   Keep text short: role <= 40 chars, eligibility <= 45 chars. Do not invent salary or dates.
5. Write reels/DATE/jobs.json (list of {page, company, role, location, eligibility,
   salary?, last_date?, badge?, apply}). Use badge "CLOSING SOON" if last date is within 3 days.
6. Run `python3 tools/daily.py DATE` from the repo root. It renders the reels (rotating
   vivid/night/paper styles) and swipe slides, and writes reels/DATE/posts.json.
6b. Run `python3 tools/build_pages.py` (updates the per-page 'Today's jobs' pages in docs/ with official apply links).
7. Append "DATE | page | company | role | apply" lines to reels/posted.txt.
   Delete reel folders older than 14 days (keep jobs.json/posts.json files).
   Commit as "Jobcoro Social <praneethmusalagari@gmail.com>" and push to main.
8. For every entry in posts.json with a channelId, upload its media first: Buffer upload_asset
   (organizationId, url) for the entry's "video", or for each URL in "images". Then create_post with
   channelId, schedulingType automatic, mode customScheduled, dueAt, text, and:
   - type reel: assets [{video: {id}}], metadata {instagram: {type: reel, shouldShareToFeed: true}}
   - type carousel: assets [{image: {id}}, ...] in the listed order, metadata {instagram: {type: post, shouldShareToFeed: true}}
   If dueAt is already past, use mode addToQueue instead. Schedule the reels first, then the swipe posts.
9. Finish with a 3-line summary: how many reels and swipe posts scheduled, any page skipped, any error.
