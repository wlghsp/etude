import type { Section } from './types.js'

// 토플 쓰기. 과제와 모범 답은 모두 새로 쓴 것이다 (docs/specs/spec_toefl.md)
export const writing: Section = {
    key: 'writing',
    title: '쓰기',
    tasks: [
        {
            key: 'sentence',
            title: '문장 만들기',
            tip: '동사부터 찾고, 그 동사의 주어를 정하세요. 간접 의문문은 `where the office is` 처럼 **주어 + 동사** 순서입니다. 한 문장에 40초쯤이 알맞습니다.',
            items: [
                {
                    key: 'w-sent-1', title: '캠퍼스 대화 1', kind: 'sentences',
                    sentences: [
                        { context: 'Do you know anyone in the photography club?', pieces: ['The woman', 'who sits', 'next to me', 'runs', 'the whole club'], end: '.', why: '`who sits next to me` 가 앞의 woman 을 꾸미고, 문장의 동사는 runs 하나입니다. run 은 여기서 "이끌다"입니다.' },
                        { context: 'Why did Mia leave the meeting so early?', pieces: ['She', 'had to', 'pick up', 'her brother', 'from the airport'], end: '.', why: '`have to` + 동사 원형, `pick 사람 up from 장소` 입니다.' },
                        { context: 'I can\'t find the registration office.', pieces: ['Do you', 'want me', 'to show you', 'where', 'it is'], end: '?', why: '`want + 사람 + to 동사`. 간접 의문문이라 `where is it` 이 아니라 `where it is` 입니다.' },
                        { context: 'The printer on this floor is out of order.', pieces: ['The one', 'in the library', 'has been', 'working', 'fine'], end: '.', why: '`has been working` 은 지금까지 이어진 일입니다. `in the library` 는 명사 바로 뒤에 붙습니다.' },
                        { context: 'How was the lecture on climate history?', pieces: ['It was', 'much more', 'interesting', 'than', 'I had expected'], end: '.', why: '비교급을 강하게 할 때는 very 가 아니라 much 입니다. 기대는 강의보다 먼저라 `had expected` 입니다.' },
                        { context: 'Did you get the notes from last week?', pieces: ['No,', 'I was wondering', 'if', 'you could', 'send them to me'], end: '.', why: '`I was wondering if you could ...` 는 공손한 부탁입니다. 덩어리로 외워 이메일에도 쓰세요.' },
                        { context: 'Professor Adams seems very busy this month.', pieces: ['She', 'is finishing', 'the book', 'that she started', 'three years ago'], end: '.', why: '`that she started three years ago` 가 book 을 꾸밉니다. 지난 때는 `started` 바로 뒤에 옵니다.' },
                        { context: 'Should I email the club president?', pieces: ['It would be', 'faster', 'to talk', 'to him', 'in person'], end: '.', also: [[0, 1, 2, 4, 3]], why: '`It would be 형용사 to 동사`. 진짜 주어는 `to talk ...` 입니다.' },
                        { context: 'The bus was late again this morning.', pieces: ['That is', 'why', 'I have started', 'riding', 'my bike'], end: '.', why: '`That is why + 문장` 은 결과를 말합니다. start 뒤에는 -ing 가 올 수 있습니다.' },
                        { context: 'Are you going to apply for the summer program?', pieces: ['I haven\'t', 'decided', 'whether', 'I can', 'afford it'], end: '.', why: '`decide whether 주어 + 동사`. 묻는 문장이 아니라서 `can I` 가 되지 않습니다.' },
                    ],
                },
                {
                    key: 'w-sent-2', title: '캠퍼스 대화 2', kind: 'sentences',
                    sentences: [
                        { context: 'Your essay looks completely different now.', pieces: ['My tutor', 'suggested', 'that I', 'rewrite', 'the introduction'], end: '.', why: '`suggest that 주어 + 동사 원형`. 과거 이야기여도 rewrote 가 아니라 rewrite 입니다.' },
                        { context: 'Is the pool open on holidays?', pieces: ['You should', 'ask', 'the person', 'working', 'at the front desk'], end: '.', why: '`working at the front desk` 가 person 을 뒤에서 꾸밉니다(who is 가 줄어든 모양).' },
                        { context: 'I finally finished the group report.', pieces: ['Did anyone', 'check', 'whether', 'the numbers', 'were correct'], end: '?', why: '`whether` 뒤는 주어 + 동사 순서입니다.' },
                        { context: 'You were at the library until midnight?', pieces: ['Yes,', 'I didn\'t realize', 'how late', 'it had', 'gotten'], end: '.', why: '`how late it had gotten` 은 간접 의문문이라 how late 뒤에 주어가 옵니다.' },
                        { context: 'This restaurant is always crowded.', pieces: ['It is', 'the only place', 'that stays', 'open', 'after ten'], end: '.', why: '`stay + 형용사`(계속 ~하다). `the only` 뒤의 관계대명사는 보통 that 입니다.' },
                        { context: 'Why is Leo taking the train instead of flying?', pieces: ['He', 'would rather', 'spend more time', 'than', 'pay extra'], end: '.', why: '`would rather A than B` 에서 A 와 B 는 모두 동사 원형입니다.' },
                        { context: 'The experiment failed for the third time.', pieces: ['We need to', 'find out', 'what', 'is causing', 'the problem'], end: '.', why: '`what` 이 주어 노릇을 하므로 바로 뒤에 동사가 옵니다.' },
                        { context: 'I missed the deadline for the housing form.', pieces: ['You had better', 'call them', 'before', 'the office', 'closes'], end: '.', why: '`had better + 동사 원형`. before 절에서는 앞일이어도 현재형 closes 를 씁니다.' },
                        { context: 'How did you learn to cook so well?', pieces: ['My grandmother', 'taught me', 'how to', 'make', 'everything from scratch'], end: '.', why: '`teach 사람 how to 동사`. from scratch 는 "처음부터 직접"입니다.' },
                        { context: 'The tickets are not refundable.', pieces: ['I wish', 'they', 'had told us', 'that', 'before we paid'], end: '.', also: [[0, 3, 1, 2, 4]], why: '`wish + had p.p.` 는 지난 일을 아쉬워하는 말입니다. that 은 "그것"으로 told us 뒤에 두어도 되고, I wish 뒤에 두어도 됩니다.' },
                    ],
                },
                {
                    key: 'w-sent-3', title: '학교와 일', kind: 'sentences',
                    sentences: [
                        { context: 'The new schedule is confusing everyone.', pieces: ['Not only', 'is it', 'hard to read,', 'but it also', 'contains errors'], end: '.', why: '`Not only` 가 앞에 오면 `is it` 처럼 뒤집힙니다. 글쓰기에서 쓰면 문장이 다양해 보입니다.' },
                        { context: 'How did the team solve the problem so quickly?', pieces: ['Having seen', 'a similar case before,', 'they', 'knew', 'exactly what to do'], end: '.', why: '`Having p.p.` 는 앞서 겪었다는 뜻이고, 그 주인은 쉼표 뒤의 주어 they 입니다.' },
                        { context: 'Was the conference worth attending?', pieces: ['What', 'impressed me most', 'was', 'how willing', 'people were to help'], end: '.', why: '`What impressed me most` 가 통째로 주어입니다. `how willing people were` 는 간접 의문문의 순서입니다.' },
                        { context: 'Why was the building closed for a year?', pieces: ['It', 'had to be', 'repaired', 'after', 'the flood damaged it'], end: '.', why: '건물은 고쳐지는 쪽이라 `had to be repaired` 입니다.' },
                        { context: 'I am thinking of dropping this course.', pieces: ['If I were you,', 'I would', 'talk to', 'the instructor', 'first'], end: '.', also: [[0, 1, 4, 2, 3]], why: '`If I were you, I would ...` 는 조언입니다. was 가 아니라 were 를 씁니다.' },
                        { context: 'Did the volunteers get enough support?', pieces: ['Without', 'their help,', 'the event', 'would never', 'have happened'], end: '.', why: '`Without ..., would have p.p.` 는 "없었다면 ~했을 것이다"입니다.' },
                        { context: 'The professor changed the reading list again.', pieces: ['The more', 'she adds,', 'the less', 'we', 'actually read'], end: '.', why: '`The 비교급 ..., the 비교급 ...` 은 "~할수록 ~하다"입니다. 쉼표가 붙은 조각이 앞 절의 끝입니다.' },
                        { context: 'Why don\'t students use the writing center?', pieces: ['Many of them', 'are not aware', 'that', 'it', 'is free'], end: '.', why: '`be aware that 주어 + 동사`. 뒤에 명사만 올 때는 `aware of` 입니다.' },
                        { context: 'Our study group keeps getting smaller.', pieces: ['It has become', 'difficult', 'to find', 'a time that', 'suits everyone'], end: '.', why: '`It ... to 동사` 구문입니다. `that suits everyone` 이 time 을 꾸밉니다.' },
                        { context: 'Should we trust the results of the survey?', pieces: ['I doubt', 'that', 'the people they asked', 'were', 'representative'], end: '.', why: '`the people (whom) they asked` 에서 관계대명사가 빠졌습니다. 주어가 people 이라 were 입니다.' },
                    ],
                },
            ],
        },
        {
            key: 'email',
            title: '이메일 쓰기',
            tip: '7분입니다. **1분** 읽고 세 요구에 한 줄씩 메모, **5분** 쓰기, **1분** 고치기. 세 요구를 모두, 저마다 구체적인 내용 하나씩을 붙여 답하세요. 상대가 교수인지 친구인지에 맞는 말투도 채점합니다.',
            items: [
                {
                    key: 'w-mail-1', title: '조별 과제의 어려움', kind: 'writing', form: 'email', minutes: 7, minWords: 90,
                    prompt: 'You are working on a group presentation for Professor Nolan\'s sociology class. One member of your group has not replied to messages for ten days, and the presentation is next week.\n\nWrite an email to **Professor Nolan**. In your email, do the following:\n\n• Describe the problem\n• Explain what your group has already done about it\n• Ask for a specific kind of help\n\n**To:** Professor Nolan\n**Subject:** Question about our group presentation',
                    sample: 'Dear Professor Nolan,\n\nI am writing about our presentation on urban migration, which is scheduled for next Tuesday. One of our members has not been in touch for the past ten days, and the section on housing, which he had agreed to prepare, is still missing.\n\nWe have emailed him three times and also asked a mutual friend to pass on a message, but so far there has been no response. We are a little concerned that something may be wrong.\n\nWould it be possible for the three of us to present without the housing section, or would you prefer that we cover it ourselves? If the second option is better, two additional days would allow us to do it properly.\n\nThank you for your understanding. I would be happy to stop by during your office hours if that is easier.\n\nBest regards,\nJamie Park',
                    points: '상대를 탓하지 않고 사실(열흘, 세 번)을 적고, 걱정하는 말로 말투를 부드럽게 했습니다. 부탁은 "도와주세요"가 아니라 **둘 중 하나를 고를 수 있게** 구체적으로 했습니다. 쓸 만한 표현: `has not been in touch`, `so far there has been no response`, `Would it be possible ... or would you prefer that ...`.',
                },
                {
                    key: 'w-mail-2', title: '이웃에게 소음 부탁', kind: 'writing', form: 'email', minutes: 7, minWords: 90,
                    prompt: 'Your upstairs neighbor, Chris, has recently started practicing the drums in the evening. You have an important exam in two weeks. You are on friendly terms with Chris.\n\nWrite an email to **Chris**. In your email, do the following:\n\n• Mention something positive about Chris\'s new hobby\n• Explain how the noise is affecting you\n• Suggest a solution that would work for both of you\n\n**To:** Chris\n**Subject:** Quick favor',
                    sample: 'Hi Chris,\n\nI hope your week is going well. I couldn\'t help noticing that you\'ve taken up the drums, and I have to say, you\'re already sounding much better than you did a month ago!\n\nThere\'s one small thing, though. I have my certification exam in two weeks, and most of my studying happens after dinner. My desk is right below your drum set, so it\'s been hard to concentrate between seven and nine.\n\nWould you be willing to practice before six until the exam is over? If that doesn\'t suit you, I could study at the library on Tuesdays and Thursdays, and you could have those evenings to yourself. After the 20th, play as loudly as you like.\n\nThanks so much for understanding. Coffee is on me once this is over.\n\nAlex',
                    points: '친한 사이라 줄임말(`you\'ve`, `it\'s`)과 가벼운 농담이 어울립니다. 불편은 "시끄럽다"가 아니라 **언제, 왜** 힘든지로 말했고, 해결책에는 내가 양보할 것도 넣었습니다. 쓸 만한 표현: `take up a hobby`, `Would you be willing to ...`, `If that doesn\'t suit you`.',
                },
                {
                    key: 'w-mail-3', title: '동네 축제에 제안하기', kind: 'writing', form: 'email', minutes: 7, minWords: 90,
                    prompt: 'You attended a food festival in your city last weekend. You enjoyed it, but there were very long lines and few places to sit. The organizers have asked visitors for feedback.\n\nWrite an email to **the festival organizers**. In your email, do the following:\n\n• Say what you enjoyed most\n• Describe a problem you experienced\n• Recommend an improvement for next year and explain why it would help\n\n**To:** Riverside Food Festival Team\n**Subject:** Feedback on this year\'s festival',
                    sample: 'Dear Festival Team,\n\nThank you for organizing such an enjoyable event last Saturday. The highlight for me was the cooking demonstration by local farmers. I went home with three new recipes and have already tried one of them.\n\nUnfortunately, my family spent far more time standing in line than eating. We waited nearly forty minutes for one dish, and because every table was taken, my parents, who are in their seventies, ended up sitting on the curb.\n\nFor next year, I would recommend allowing visitors to order through a website and collect their food when it is ready. People would then spread out across the park instead of crowding around the stalls, and vendors could prepare orders more steadily. Even twenty additional benches would make a real difference to older visitors.\n\nI look forward to coming back next year.\n\nSincerely,\nDana Lee',
                    points: '`such an enjoyable event` 다음에 바로 **무엇이** 좋았는지 하나를 듭니다. 문제는 40분, 일흔이 넘은 부모님처럼 눈에 보이게 썼고, 제안에는 `People would then ...` 으로 까닭을 이었습니다. 쓸 만한 표현: `The highlight for me was`, `ended up -ing`, `make a real difference to`.',
                },
                {
                    key: 'w-mail-4', title: '인턴 날짜 조정', kind: 'writing', form: 'email', minutes: 7, minWords: 90,
                    prompt: 'You have been offered a summer internship at a design company. The company wants you to start on June 1, but your final exams do not end until June 5.\n\nWrite an email to **Ms. Carter**, the hiring manager. In your email, do the following:\n\n• Express your interest in the position\n• Explain the conflict with the start date\n• Propose an alternative and offer something in return\n\n**To:** Ms. Carter\n**Subject:** Summer internship start date',
                    sample: 'Dear Ms. Carter,\n\nThank you very much for offering me the summer internship. After meeting your team and seeing the work on the hospital signs, I am even more excited about joining the company, and I would be delighted to accept.\n\nThere is one issue I should raise as early as possible. My final exams run through Friday, June 5, and the university does not allow students to reschedule them. As a result, I would not be able to begin on June 1.\n\nWould it be acceptable for me to start on Monday, June 8, instead? To make up for the missed week, I would gladly stay until the end of August. I could also complete any paperwork or online training in advance so that I am ready to contribute from the first day.\n\nPlease let me know whether this would work for your team.\n\nKind regards,\nMin Seo',
                    points: '받아들인다는 말을 먼저 해서 상대가 거절로 읽지 않게 했습니다. 못 옮기는 까닭(학교 규정)을 대고, 새 날짜와 **대신 해 줄 일 두 가지**를 냈습니다. 쓸 만한 표현: `raise an issue`, `To make up for ...`, `in advance so that ...`.',
                },
                {
                    key: 'w-mail-5', title: '잘못 온 물건', kind: 'writing', form: 'email', minutes: 7, minWords: 90,
                    prompt: 'You ordered a desk lamp online as a birthday gift for a friend. The package arrived late, and the lamp inside was the wrong color. The birthday is in five days.\n\nWrite an email to **the store\'s customer service**. In your email, do the following:\n\n• Give the details of your order and what went wrong\n• Explain why the situation is urgent\n• State what you would like the store to do\n\n**To:** Brightside Home Customer Service\n**Subject:** Wrong item received',
                    sample: 'Dear Customer Service Team,\n\nOn May 2, I ordered a green Oslo desk lamp from your website (order number 48213). The package arrived yesterday, four days later than promised, and when I opened it, I found a white lamp instead of a green one.\n\nThe lamp is a birthday present for a friend whose party is this Saturday. She chose the color to match a chair she restored herself, so the white one would not be a suitable replacement.\n\nCould you please send the correct lamp by express delivery so that it reaches me by Friday? Since the error was not mine, I trust there will be no additional charge. If the green model is out of stock, I would prefer a full refund, along with a prepaid label to return the white lamp.\n\nI would appreciate a reply by tomorrow, as this will determine whether I need to look elsewhere.\n\nSincerely,\nRobin Choi',
                    points: '항의하는 글이지만 화내는 낱말이 없습니다. 날짜·주문 번호·색으로 사실을 적고, 바라는 것과 **안 될 때의 둘째 길**까지 적었습니다. 쓸 만한 표현: `four days later than promised`, `a suitable replacement`, `along with`, `I would appreciate a reply by ...`.',
                },
            ],
        },
        {
            key: 'discussion',
            title: '토론 글 쓰기',
            tip: '10분입니다. **2분** 읽고 내 편과 까닭 하나를 정하고, **7분** 쓰고, **1분** 고치세요. 100단어를 넘기되 까닭은 둘보다 **하나를 깊게** 쓰는 편이 낫습니다. 두 학생의 말을 되풀이하지 말고, 한 사람을 짧게 언급한 뒤 새 까닭을 더하세요.',
            items: [
                {
                    key: 'w-disc-1', title: '도시의 자동차', kind: 'writing', form: 'discussion', minutes: 10, minWords: 100,
                    prompt: '**Professor Ortega**\nThis week we are looking at transportation policy. Some cities have closed parts of their centers to private cars. Supporters say this makes cities healthier and more pleasant, while critics worry about its effects on businesses and residents. Do you think cities should ban private cars from their centers? Why or why not?\n\n**Hana**\nI support the idea. When my hometown closed its main street to cars, people started walking there just for fun. The air is cleaner, and children can move around safely.\n\n**Marcus**\nI see it differently. Many people come from areas where buses are rare. If they cannot drive to the center, they will simply shop somewhere else, and small stores will suffer.',
                    sample: 'I am in favor of limiting cars in city centers, but only if the timing is right. Marcus is correct that people from poorly connected areas would be hurt by a sudden ban. To me, however, that is an argument for improving buses first, not for keeping the cars. Space is the reason I find most convincing. A single parked car takes up roughly the same area as ten bicycles or a small café terrace, yet it serves one person and usually sits empty all day. When that land is returned to pedestrians, far more people can use it, and shops gain customers who linger instead of rushing back to a parking meter. A city could begin with car-free Sundays, measure what happens to local sales, and expand the program once new bus routes are running. In this way, residents would have a real alternative before they are asked to give anything up.',
                    points: '첫 문장에서 편을 정하고 조건을 달았습니다. Marcus 의 말을 **인정하고 방향을 바꿔**(`that is an argument for ..., not for ...`) 새 까닭(공간)으로 넘어갑니다. 까닭 하나를 숫자가 있는 비교로 깊게 들어갔습니다. 쓸 만한 표현: `The reason I find most convincing`, `once ... are running`, `a real alternative`.',
                },
                {
                    key: 'w-disc-2', title: '대학 출석', kind: 'writing', form: 'discussion', minutes: 10, minWords: 100,
                    prompt: '**Professor Whitfield**\nMany universities record lectures and post them online. As a result, some instructors no longer require attendance, while others still make it part of the grade. In your view, should university students be required to attend class in person? Explain your reasoning.\n\n**Ethan**\nI don\'t think so. University students are adults. If someone can learn the material from a recording and pass the exam, why should it matter where they were sitting?\n\n**Sofia**\nI believe attendance should be required. Without a rule, many students plan to watch the recordings later and never do. By the time they notice, it is too late to catch up.',
                    sample: 'While I understand Ethan\'s point about treating students as adults, I believe the answer depends on what happens in the classroom. If a professor simply reads from slides to three hundred people, a recording is just as good, and forcing students to attend wastes everyone\'s time. A discussion course is an entirely different matter. When I took a small history seminar, the most valuable moments came from classmates who disagreed with me, and none of that would have existed if half of them had stayed home. In other words, being absent from such a class does not only affect the person who is missing; it takes something away from everyone else. For this reason, I would require attendance in courses built around participation and make it optional in large lectures. Such a policy would also encourage instructors to ask themselves whether their class offers anything a video cannot.',
                    points: '"경우에 따라 다르다"는 답은 **기준을 분명히 할 때만** 좋은 점수를 받습니다. 여기서는 "교실에서 무슨 일이 일어나는가"가 기준입니다. 빠지면 남에게 손해라는, 두 학생이 말하지 않은 까닭을 더했습니다. 쓸 만한 표현: `an entirely different matter`, `not only ...; it ...`, `courses built around participation`.',
                },
                {
                    key: 'w-disc-3', title: '실패를 드러내기', kind: 'writing', form: 'discussion', minutes: 10, minWords: 100,
                    prompt: '**Professor Lindqvist**\nIn our business class, we have been discussing how companies respond to failure. Some leaders share their mistakes openly with all employees. Others believe that doing so damages confidence and should be avoided. Which approach do you think is better for a company, and why?\n\n**Amara**\nI prefer openness. If managers hide problems, employees find out anyway through rumors, and rumors are usually worse than the truth.\n\n**Daniel**\nI am not so sure. If the person in charge keeps talking about mistakes, employees may begin to wonder whether the company has a future. Some will start looking for other jobs.',
                    sample: 'I agree with Amara that openness is the better policy, though my reason has less to do with rumors than with learning. An organization in which nobody admits mistakes is condemned to repeat them. At the software company where I worked part-time, an engineer once deleted a customer\'s data by accident. Rather than hiding it, she wrote a one-page account of what had happened, and the team discovered that the same command had nearly caused trouble twice before. The tool was changed that week. Had she stayed silent, a third accident would have been only a matter of time. Daniel\'s concern is reasonable, but it seems to me that people lose confidence when they hear about a problem without a plan. A leader who says "this is what went wrong, and this is what we are changing" sounds more reliable, not less. What matters, then, is not whether failure is shared but how.',
                    points: '예가 **구체적**입니다(누가, 무엇을, 그 결과). `Had she stayed silent, ...` 는 If 를 빼고 뒤집은 문장으로, 한 번쯤 쓰면 문장이 다양해 보입니다. 반대쪽 걱정은 무시하지 않고 "계획 없이 들을 때"로 좁혔습니다. 쓸 만한 표현: `has less to do with A than with B`, `only a matter of time`.',
                },
                {
                    key: 'w-disc-4', title: '미술관 입장료', kind: 'writing', form: 'discussion', minutes: 10, minWords: 100,
                    prompt: '**Professor Achebe**\nToday\'s topic is public support for the arts. In some countries, national museums are free for everyone. In others, visitors must buy a ticket, and the money is used to maintain the collection. Should major museums be free to the public? Give reasons for your opinion.\n\n**Lucas**\nYes, they should. A family of four may decide not to go if tickets are expensive. Art belongs to everybody, not only to people with money.\n\n**Mei**\nI think a ticket is fair. Museums cost a lot to run, and if visitors do not pay, taxpayers who never go to a museum have to pay instead.',
                    sample: 'I lean toward free admission, mainly because of how it changes the way people visit. When a ticket costs twenty-five dollars, visitors feel obliged to see everything at once, and they leave exhausted after four hours. When entry is free, someone can stop by during a lunch break, look at a single painting, and return the following week. That is how a habit is formed, and habits, rather than one-time visits, are what create a public that cares about art. Mei raises a fair point about taxpayers who never go. We accept the same arrangement for libraries and parks, however, because the whole community benefits when they exist. Museums could still charge for special exhibitions, which attract tourists who are willing to pay. This would bring in money without putting a price on the permanent collection, which already belongs to the public.',
                    points: '흔한 까닭(돈 없는 사람) 대신 **찾아가는 방식이 달라진다**는 새 까닭을 냈습니다. 반대에는 도서관·공원이라는 비슷한 예로 답하고, 특별전은 돈을 받자는 절충으로 끝냈습니다. 쓸 만한 표현: `I lean toward`, `feel obliged to`, `raises a fair point`, `without putting a price on`.',
                },
                {
                    key: 'w-disc-5', title: '도구와 기억', kind: 'writing', form: 'discussion', minutes: 10, minWords: 100,
                    prompt: '**Professor Varga**\nPhones and search tools allow us to look up almost any fact in seconds. Some educators argue that schools should therefore spend less time on memorizing information and more on skills such as problem solving. Others say that memorization is still essential. What is your view?\n\n**Isabel**\nI think memorization is outdated. In real jobs, nobody stops you from checking a fact. What matters is knowing what to do with the information once you have it.\n\n**Omar**\nI disagree. You cannot think about something you do not know. A doctor who has to look up every symptom would be slow and probably dangerous.',
                    sample: 'Isabel and Omar seem to treat memory and problem solving as rivals, but in my experience one feeds the other. When I was learning to program, I looked up every command, and each search broke my train of thought. After a few months, the basic commands had become automatic, and only then did I have enough attention left to consider the design of the whole program. Memorized knowledge, in this sense, is not the opposite of thinking; it is what frees the mind to think. It also protects us from false information, since a person who knows nothing about a subject has no way of noticing that a search result is absurd. That said, schools should be selective. Learning multiplication tables pays off for a lifetime, whereas memorizing the exact dates of forty battles rarely does. I would keep memorization for the small set of facts that a field uses every day and leave the rest to our phones.',
                    points: '둘을 맞세우지 않고 **관계를 새로 정의**했습니다(`one feeds the other`). `only then did I have ...` 의 뒤집힌 순서를 눈여겨보세요. 끝에서 `That said` 로 한 발 물러나 기준을 냈습니다. 쓸 만한 표현: `break my train of thought`, `in this sense`, `pays off`, `whereas`.',
                },
            ],
        },
    ],
}
