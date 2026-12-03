---
title: Cybersecurity, Residential IP Pool
date: 2026-12-01 21:14:08
tags: cybersecurity
---

Cyberattacks have become far more *interesting* in the era of AI. 

I like to think of them as the Defense Against the Dark Arts in the *Harry Potter* series, constantly evolving, subtle, and requiring equally clever countermeasures.

Recently, I learnt an inventorying the form (摸底表单结构) bot behaviors which does not targeting on form submittion (i.e. /signin /signup) but a preperation and evaluation of putting up scripts to attach a site. It is like a burglar checking where the doors, locks, and cameras are without trying to break in yet.

Of course, this is done using bots with rotating IP addresses. To bypass standard commercial VPN and datacenter IP blocks, operators purchase access to **residential IP pools**. The pool can be very huge, the rotated residential ips have literally no way to block or throtthling. Per visit, per ip, a few pages, leave.

These residential ips are real ips, from your home wifi (or starlink nowdays), via your mobile.

## Residential IP Pool

>Where do the operators get the residential ips?
>
>Free app you installed on your mobile, quite commonly.

free app installation ->  
app developer partners with a proxy network to bundle a third-party monetization SDK into the app ->  
the SDK maintains a persistent background connection (socket) with the proxy provider's server ->  
when the phone is idle, charging, and connected to the internet (wifi or roaming data), the SDK silently routes a web request through the device to visit a target page and sends the response back ->  
just like that, the form inventory step is completed through a legitimate consumer IP.

This is not very hard to understand, it is a real revenue stream for many free app developers. Typically, disclosure of this SDK is buried deep inside lengthy Terms of Service and Privacy Policies. Even tech-savvy users rarely read those agreements word for word before installing a free app, let alone everyday users who may not be aware of background proxy abuse.

To reduce legal risks, these proxy providers prefer countries like KH, LT, NL etc

## Credential-Stuffing Pass

Websites or web-services block single IP address that make thousands of failed login attempts, attackers route each login attempt through a different residential ip address (like a real home internet connection). If the bot operator already has a large pool of clean residential proxies, they can easily swith from sliently "inventorying" the page to running a full credential-stuffing pass at scale.

一旦他们完成了前期的“表单摸底”，随时可以切换到真正的批量撞库阶段。

Credential-stuffing stage,
1. operator script picks one email:pwd from past third party data breaches.
2. sends login request via residential ip at a steady, low and slow rate
3. inspect the server response, store the "Hit" email:pwd ones.

## Next Step and Monetization

Once the pass finishes, valid accounts are either tested further or sold on underground markets.

Consider a hypothetical scenario: an attacker successfully credential-stuffs the personal account of an employee at a well-known company, discovers password reuse on their work credentials, and uses that foothold to intrude into the business's core internal systems. What started as a quiet one-second page load on a login form becomes the entry point for a much larger breach.

## What I Will Do

1. **Build monitoring and metrics to catch early signals:** Track traffic patterns, form views, and authentication events so reconnaissance activity stands out before it escalates into an attack.
2. **Offload critical security flows to established providers:** Hand over sensitive operations, such as user auth, login protection, and transactions, to mature, battle-tested platforms rather than reinventing the wheel.
3. **Learn offense to strengthen the defense:** Attack and defense are two sides of the same coin (是矛也是盾). Understanding how attackers probe and exploit systems directly informs better ways to protect them.
4. **Replicate critical assets and rotate secrets periodically:** Maintain reliable backups of important data and regularly rotate API keys, tokens, and credentials to limit the blast radius if anything is ever exposed.

---

In the end, I want to leave you with a quoate from the beloved Warren Buffett,
> *Kindness is costless but also priceless.*

