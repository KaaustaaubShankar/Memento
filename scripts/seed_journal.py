"""Seed the journal table with the 7-day demo journal used in the hackathon demo.

The entries follow a fictional patient over one week as their son, Dave, helps
them reconnect with memories through notes, photos and cooking burritos.

Usage:  python scripts/seed_journal.py   (reads DB_* variables, see backend/.env.example)
"""
import os

import psycopg2

linktoimage = "c"

journal_entries = [
    """This morning, I found a note next to my bed labeled "Call Dave about the doctor's appointment." I spent a good minute wondering who Dave could be. I saw his contact image and he looks a lot like me. It's unsettling not to remember who some people are. Later, a man called Dave came by. He said he's my son. We talked about my health and upcoming doctor's visit. He brought Chipotle and it was really good. He told me that I could make something like this if I went to Kroger to buy the ingredients: rice, beans, and tortillas. He told me to send him a picture of the finished burrito. He seemed nice.""",
    """I found myself standing in the middle of Kroger, holding a shopping list I don't remember writing. The list had simple items: rice, beans, and tortillas. But, why am I here? The last thing I recall was wanting to make burritos. Did Dave suggest coming here? It's all a bit fuzzy. Anyway, after I bought the ingredients, I made two burritos and they were pretty good. But they were not as good as Chipotle. I feel like I'm forgetting to do something.""",
    """This morning started with a sense of accomplishment; I remembered the burritos from yesterday, albeit not as tasty as Chipotle's. As I cleaned up, I found a note on the fridge written in my handwriting, "Send Dave a picture of the burrito." That's what I forgot! I quickly took a photo of the remaining burrito and sent it to Dave. His reply was instant, filled with laughing emojis and a "Looks delicious! Proud of you, Dad." Dad. That word echoed in my mind. Dave is not just someone who looks a lot like me; he is my son, a part of me. It's a strange feeling, knowing so much yet so little about someone so important.""",
    """Dave came over today. Seeing him in person, there's no denying the resemblance; it's like looking into a mirror from the past. He brought a photo album, flipping through pages of memories, some familiar, others like stories from another's life. "This is us camping," he pointed to a picture, "You loved making campfire burritos." Suddenly, the trip to Kroger, the attempt at making burritos—it all made sense. It wasn't just about recreating a meal; it was about reconnecting with a past that keeps slipping away from me. Dave hugged me before he left, a simple gesture that filled the room with warmth and love.""",
    """I woke up today feeling more connected to my surroundings. The notes, the photos, Dave's visits—they're all breadcrumbs leading me back home, to myself. I decided to make burritos again, this time adding my own twist, something from the faded edges of my memory. As I cooked, I realized why Dave had encouraged me to make them. It's not the burritos that matter; it's the act of remembering, of doing something that once brought joy. I sent Dave a picture, not expecting praise, but as a thank you for guiding me through the fog.""",
    """Dave surprised me with a visit today. "Let's go for a drive," he said. We ended up at Kroger, but this time, it wasn't about buying ingredients. We walked through each aisle slowly, Dave pointing out different foods, sharing stories about our family's cooking adventures. Apparently, I was the chilli cookoff champion and I used a lot of spices. That explains why I like chilli. Each story was a piece of me, returned through his words. Back home, as we cooked together, I realized these moments are my lifeline, anchoring me to the world, to Dave, to who I am.""",
    """Today was a good day. I sat by the window, reflecting on the past week. The journey from confusion to clarity isn't linear; it's filled with moments of both loss and discovery. Dave is more than a son; he's my bridge to the past and my guide in the present. And the tortillas? They're more than just an ingredient; they're a symbol of connection—to my culture, to my family, and to the memories that shape us. I may not always remember the specifics, but the feelings they evoke, the sense of belonging and love, are unforgettable. As I close today's entry, I'm filled with gratitude for Dave, for the reminders"""]

entrydate = ["2021-10-01", "2021-10-02", "2021-10-03", "2021-10-04", "2021-10-05", "2021-10-06", "2021-10-07"]


def main():
    conn = psycopg2.connect(
        host=os.environ["DB_HOST"],
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ["DB_PASSWORD"],
        port=os.environ.get("DB_PORT", "5432"),
    )
    cur = conn.cursor()
    for entrytext, date in zip(journal_entries, entrydate):
        cur.execute("INSERT INTO journal (entrydate, linktoimage, entrytext) VALUES (%s, %s, %s)", (date, linktoimage, entrytext))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
