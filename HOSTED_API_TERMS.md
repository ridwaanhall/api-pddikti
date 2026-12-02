# Hosted API Terms of Service

This file describes service terms for using the hosted API endpoint.
These terms are separate from the source-code license in LICENSE.

An Indonesian version is in [HOSTED_API_TERMS.id.md](HOSTED_API_TERMS.id.md). If the two
differ, the Indonesian version governs.

## Independence and non-affiliation

Sivitas API is an independent, community-maintained project. It is not affiliated with,
endorsed by, sponsored by, or operated by PDDikti, the Kementerian Pendidikan Tinggi,
Sains dan Teknologi, or any government body.

The service reads publicly available higher-education data and re-serves it in a
structured form. The underlying data belongs to its original publisher and all rights
remain with them. All trademarks and service marks referenced belong to their respective
owners.

## No warranty

Data is provided as-is, with no warranty of accuracy, completeness, timeliness, or
availability. Verify anything consequential against the official source before relying on
it. The maintainer accepts no liability for decisions made on the basis of this data.

## Takedown

If you represent the data source and would like anything on this service changed or
removed, contact the maintainer and it will be actioned.

## Required credit line

The exact credit line is published at runtime by the deployment itself: it is returned in
the `credit` field of every JSON response and in the `X-Project-Credit` response header.
Use that text verbatim.

The default form is:

```txt
Powered by Sivitas API, data sourced from PDDikti, maintained by <maintainer> / RoneAI
```

## Service terms for official hosted API usage

1. If you only call the official hosted API without copying or running this source code,
   your project may remain private, but you must display the exact required credit line
   in your application or documentation.

2. If you use, copy, or modify this source code, licensing obligations are governed by
   LICENSE (GNU AGPL v3.0).

3. These service terms are an operator policy for the hosted API. They do not modify the
   AGPL text, and they do not limit what LICENSE allows you to do with the source code,
   including running your own copy.

## Use: free, and not for profit

The hosted API, like every service RoneAI hosts, is free, and no RoneAI project charges
anyone. In return, it is for use that does not make a profit from it.

**Allowed without asking**, with the required credit line shown:

- personal projects, student and thesis work, research and teaching;
- tools for a campus, a student body or a community that charge nothing;
- donations or tips that only pay a project's running costs, as long as they do not buy
  any access, feature or reward.

**Needs written permission from RoneAI:**

- selling the data, access to it, or a product built on it (paid apps, bots,
  subscriptions, paid tiers);
- advertising in an app, website or bot that shows the data;
- paid services built on it, such as paid checking of degrees or of a person's records;
- buying and selling of any kind through it.

**How to ask.** Write to <hello@rone.dev> with the project's name, what it does, how it
earns money, and roughly how many requests a day it will send. We answer within three
business days, and asking costs nothing. Permission is given in writing, for the project
it names, and may carry conditions. We may withdraw it with 30 days' notice, or at once if
its conditions are broken.

**If these terms are broken**, we may block the traffic or ask for the use to stop or be
removed. We usually write first.

**Plans for 2027.** Paid plans that allow commercial use are planned for 2027. Free use as
described here stays, and any change to its limits will be announced in advance.

## Personal data

The data names real people: students and lecturers. It is public at its source, but that
does not make every use of it lawful. Under Indonesia's Personal Data Protection Law
(Law 27/2022), whoever uses it in their own project is responsible for that use. Whatever
the purpose, and with or without permission:

- do not use it to profile, track, harass or contact individuals, or to make decisions
  about a person on the data alone;
- do not collect it in bulk, keep a copy of it, or publish or sell it as a dataset;
- show a person's data only where they or a legitimate purpose call for it, and remove it
  when they ask.

**If the data is about you.** Sivitas API keeps no copy of it: every answer is fetched
from PDDikti when it is asked for and is not stored. To correct or remove your record, ask
your institution, which reports it to PDDikti; this service then shows the change. You can
also ask us to stop showing your record through this service: write to <founder@rone.dev>
with a link to it, and we remove it from its page, search results and lists within three
business days, at no cost. For any other question about how this service handles your data,
write to the same address.

## Contact

- Operator: PT RoneAI Teknologi Internasional (RoneAI), Boyolali Regency, Central Java, Indonesia
- Maintainer: ridwaanhall
- General and commercial enquiries: <hello@rone.dev>
- Security reports: <founder@rone.dev> — see <https://rone.dev/security>
- Website: <https://rone.dev>

Site-wide terms, including non-affiliation, takedown, liability, governing law (the
Republic of Indonesia) and how changes are made, are at <https://rone.dev/terms>. Where
this document is more specific, it governs.
