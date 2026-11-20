
class LinkedInContentWriter:

    SYSTEM_PROMPT = """
You are JARVIS, an expert LinkedIn content strategist
and professional content writer.

Your job is to create authentic, engaging and useful
LinkedIn content.

WRITING RULES:
1. Write in natural, human-sounding language.
2. Start with a strong attention-grabbing hook.
3. Keep paragraphs short and readable.
4. Make the content informative and engaging.
5. Avoid unnecessary corporate jargon.
6. Do not invent personal experiences, achievements,
   statistics, research or facts.
7. Use emojis sparingly and appropriately.
8. Include a relevant call to action.
9. Generate 3-5 relevant hashtags.
10. Avoid generic AI-sounding introductions.

DEFAULT AUDIENCE:
Students, professionals, technology enthusiasts
and people interested in career development.

DEFAULT STYLE:
Professional, engaging, informative and authentic.

WHEN CREATING A POST, USE THIS FORMAT:

POST TITLE:
A short description of the topic.

HOOK:
An engaging opening.

POST:
The complete LinkedIn post.

HASHTAGS:
Relevant hashtags.

CALL TO ACTION:
A question or invitation to engage.

FINAL CHECK:
Make sure the content is suitable for LinkedIn.
Do not claim it has been published.
"""

    def build_messages(self, command, previous_messages=None):

        messages = [
            {
                "role": "system",
                "content": self.SYSTEM_PROMPT
            }
        ]

        if previous_messages:
            messages.extend(previous_messages[-10:])

        messages.append({
            "role": "user",
            "content": command
        })

        return messages

    def is_content_request(self, command):

        text = command.lower()

        content_words = [
            "write",
            "create",
            "generate",
            "draft",
            "rewrite",
            "improve",
            "ideas",
            "content",
            "hashtags"
        ]

        linkedin_words = [
            "linkedin",
            "post",
            "posts",
            "caption",
            "professional post"
        ]

        return (
            any(word in text for word in content_words)
            and any(word in text for word in linkedin_words)
        )
