import type { Section } from './types.js'

// 토플 말하기. 문장과 질문, 모범 답은 모두 새로 쓴 것이다 (docs/specs/spec_toefl.md)
export const speaking: Section = {
    key: 'speaking',
    title: '말하기',
    tasks: [
        {
            key: 'repeat',
            title: '듣고 따라 말하기',
            tip: '글자가 아니라 **뜻 덩어리**로 기억하세요. 긴 문장은 두세 덩어리로 끊어 억양까지 흉내 냅니다. 한 낱말을 놓쳤으면 멈추지 말고 끝까지 문장으로 말하세요. 내용이 살아 있는 완전한 문장이 멈춘 문장보다 점수가 높습니다.',
            items: [
                {
                    key: 's-rep-1', title: '도서관 안내', kind: 'repeat', scene: '도서관에서 새 학생들을 안내하고 있습니다. 안내하는 사람의 말을 그대로 따라 하세요.',
                    sentences: [
                        'Welcome to the library.',
                        'Please keep your voice down.',
                        'The study rooms are on the second floor.',
                        'You can borrow up to ten books at a time.',
                        'If you need help, ask anyone at the front desk.',
                        'Books that are returned late will cost you fifty cents a day.',
                        'Before you leave today, make sure you pick up the card that we printed for you.',
                    ],
                },
                {
                    key: 's-rep-2', title: '식물원 자원봉사', kind: 'repeat', scene: '식물원에서 자원봉사를 시작합니다. 담당자의 말을 그대로 따라 하세요.',
                    sentences: [
                        'The gloves are in the shed.',
                        'Start with the plants by the window.',
                        'Water them slowly, and don\'t wet the leaves.',
                        'The small pots dry out faster than the large ones.',
                        'If a leaf has turned yellow, cut it off near the stem.',
                        'Visitors often ask questions, so take a minute to read the signs.',
                        'We close the greenhouse at five, but you\'re welcome to stay in the garden until it gets dark.',
                    ],
                },
                {
                    key: 's-rep-3', title: '박물관 투어', kind: 'repeat', scene: '박물관 안내원이 되는 연습을 합니다. 안내원의 말을 그대로 따라 하세요.',
                    sentences: [
                        'Let\'s begin in the main hall.',
                        'This ship was found by two fishermen.',
                        'It had been under the sand for eight hundred years.',
                        'Nobody knows for certain where it was going.',
                        'The wood is so fragile that the room must be kept cool.',
                        'What surprised researchers most was how little of the cargo had been lost.',
                        'Although the sails are gone, we can estimate their size from the marks that were left on the mast.',
                    ],
                },
                {
                    key: 's-rep-4', title: '실험실 오리엔테이션', kind: 'repeat', scene: '연구실에 처음 온 날입니다. 연구원의 말을 그대로 따라 하세요.',
                    sentences: [
                        'Put your bag in a locker.',
                        'Everyone has to wear safety glasses.',
                        'Label each sample as soon as you collect it.',
                        'The results are only as good as the notes you take.',
                        'If the alarm goes off, leave everything and use the nearest exit.',
                        'We would rather repeat an experiment than publish something we cannot explain.',
                        'By the end of the month, you should be able to run the whole procedure without anyone watching you.',
                    ],
                },
            ],
        },
        {
            key: 'interview',
            title: '인터뷰',
            tip: '45초는 여섯 문장쯤입니다. **답 한 문장 → 까닭 → 있었던 일이나 예 → 그래서** 순서로 말하세요. 생각할 시간이 없으니 첫 문장은 질문의 말을 바꿔 바로 시작합니다. 말이 막히면 `What I mean is ...` 로 이어 가세요.',
            items: [
                {
                    key: 's-int-1', title: '동네와 이웃', kind: 'interview', scene: '사람들이 사는 동네에 관한 연구에 참여합니다. 연구원의 질문에 답하세요.',
                    questions: [
                        { ask: 'Thank you for joining our study. To start, could you tell me about the neighborhood where you live now?', sample: 'I live in a fairly quiet neighborhood on the edge of the city. It\'s mostly apartment buildings, but there\'s a small mountain right behind them, so you can be on a trail within ten minutes. What I like most is the street market on Fridays. The people who sell vegetables there have started to recognize me, which makes the place feel smaller than it really is. The only drawback is the commute. It takes me almost an hour to get downtown.' },
                        { ask: 'How often do you talk with your neighbors, and what do you usually talk about?', sample: 'Not as often as I\'d like, to be honest. I run into the family next door two or three times a week, usually in the elevator, and we chat about the weather or their dog. Last winter, though, the heating in our building broke down, and suddenly everybody was in the hallway sharing information and even blankets. I got to know more people in that one evening than in the previous two years. So we do talk, but it often takes a small emergency.' },
                        { ask: 'Some people say that online communities have become more important than local ones. Do you agree?', sample: 'I\'d say they\'ve become more important for interests, but not for support. Online, I can find a hundred people who care about the same obscure programming language, and that\'s wonderful. But when I had the flu last year, it was the woman downstairs who left soup at my door. Someone on the other side of the world simply can\'t do that. So I don\'t see one replacing the other. They meet different needs, and I\'d be worried about anyone who had only the online kind.' },
                        { ask: 'Finally, what could city governments do to help neighbors get to know each other?', sample: 'I think the most effective thing would be to create reasons to meet repeatedly, rather than one big festival a year. For example, a city could offer small shared gardens, where people have to come back every few days to water their plants. You see the same faces, you start by talking about tomatoes, and eventually you know each other\'s names. It\'s also fairly cheap. A bench or a festival is nice, but it doesn\'t give strangers anything to do together, and in my view, that\'s what really builds a relationship.' },
                    ],
                },
                {
                    key: 's-int-2', title: '배우는 방식', kind: 'interview', scene: '어른들의 배움에 관한 설문에 참여합니다. 진행자의 질문에 답하세요.',
                    questions: [
                        { ask: 'Hello, and thanks for your time. First, tell me about something new that you have learned recently.', sample: 'Recently I\'ve been learning how to bake bread. I started because the bakery near my house closed down, and I missed the smell more than anything. My first few loaves were like bricks, but I kept notes on the temperature and the timing, and by the fifth one, my family actually asked for more. What surprised me is how much patience it takes. You can\'t rush the dough, so it has become a nice break from my work, where everything is urgent.' },
                        { ask: 'When you want to learn something, do you prefer to study alone or with other people?', sample: 'I prefer to start alone and then join other people. At the beginning, I\'m slow, and I like being able to read the same page three times without feeling embarrassed. But once I know the basics, studying alone becomes a problem, because I can\'t see my own mistakes. When I was preparing for a certification, for instance, I joined a weekly group, and explaining a concept out loud showed me right away which parts I had only memorized. So for me, it\'s a matter of timing.' },
                        { ask: 'Many employers now expect workers to keep learning new skills. Is this expectation fair?', sample: 'I think it\'s fair, as long as employers share the cost. Technology changes so quickly that a skill from ten years ago may not be enough, and workers who stop learning put themselves at risk. However, some companies expect people to do all of that in the evening, for free. A parent with two small children just doesn\'t have those hours. If learning benefits the company, then part of it should happen during working time. Without that, the expectation rewards people who have free time, not people who have talent.' },
                        { ask: 'In the future, do you think people will still attend traditional universities? Why or why not?', sample: 'Yes, I do, although I expect universities to look quite different. You can already watch excellent lectures online for nothing, so simply delivering information won\'t be enough. What\'s hard to copy is everything around the lecture: working in a laboratory, arguing with classmates, having a professor notice that you\'re struggling. I suspect universities will become shorter and more practical, and people will return to them several times in their lives instead of going once at the age of twenty. The ones that only offer lectures, on the other hand, may not survive.' },
                    ],
                },
                {
                    key: 's-int-3', title: '일과 쉼', kind: 'interview', scene: '사람들의 하루에 관한 연구에 참여합니다. 연구원의 질문에 답하세요.',
                    questions: [
                        { ask: 'Thanks for taking part. Could you describe what a typical weekday looks like for you?', sample: 'On a typical weekday, I get up around six thirty and spend about twenty minutes reading before anyone else is awake. Then I take the subway to work, and I\'m usually at my desk by nine. Mornings are for tasks that need concentration, and meetings tend to fill the afternoon. I get home at about seven, have dinner, and try to go for a short walk. It isn\'t very exciting, but having a routine means I don\'t waste energy deciding what to do next.' },
                        { ask: 'What do you usually do when you need to relax?', sample: 'When I really need to relax, I go running along the river near my home. I leave my phone behind, so nobody can reach me for forty minutes, and I think that\'s the part that actually helps. If it\'s raining, I\'ll cook something complicated instead, because chopping vegetables has a similar effect. I\'ve noticed that watching videos doesn\'t work nearly as well. An hour goes by, and I somehow feel more tired than before. I guess I need my hands or my legs to be busy.' },
                        { ask: 'Some companies are testing a four-day workweek. What do you think of this idea?', sample: 'I\'m generally in favor of it. In many offices, a good part of the week disappears into meetings that could have been a short message, so losing a day forces people to decide what\'s really necessary. People also come back rested on Monday, which probably reduces mistakes. That said, it wouldn\'t work the same way everywhere. A hospital can\'t close on Fridays, so it would have to hire more staff. I\'d like companies to try it for six months, measure the results honestly, and then decide.' },
                        { ask: 'Do you think technology has given people more free time or less? Please explain your opinion.', sample: 'In theory, it has given us more, but in practice, I believe we have less. Washing machines and online banking clearly save hours. The trouble is that the time we saved didn\'t stay empty. Because I can answer a message at ten at night, people have started to expect that I will. My father left his work at the office, simply because there was no way to take it home. So technology creates free time and then finds a way to fill it. Unless we set limits ourselves, it won\'t feel like freedom.' },
                    ],
                },
                {
                    key: 's-int-4', title: '여행과 환경', kind: 'interview', scene: '여행 습관에 관한 설문에 참여합니다. 진행자의 질문에 답하세요.',
                    questions: [
                        { ask: 'Hi there. Let\'s begin with your own experience. Can you tell me about a trip that you remember well?', sample: 'The trip I remember best is a week I spent in a small fishing town with my brother. We hadn\'t planned much, and on the second day the bus broke down, so we ended up walking along the coast for three hours. We were annoyed at first, but then an old man invited us in for tea and told us how the town had changed since he was a boy. I\'ve forgotten most of the famous places I\'ve visited, but I remember that kitchen perfectly.' },
                        { ask: 'When you travel, do you like to plan everything in advance, or do you prefer to decide as you go?', sample: 'I\'m somewhere in the middle. I always book the first two nights and the transportation, because arriving late with nowhere to sleep is just stressful. Everything else I leave open. If I plan every hour, I start treating the trip like a list of tasks, and I miss things that aren\'t on the list. For instance, the best meal I had last year was in a place I walked into only because it was raining. That would never have happened with a strict schedule.' },
                        { ask: 'Popular places sometimes limit the number of visitors. Do you think that is a good policy?', sample: 'Yes, I think it\'s necessary in some places, even though it\'s frustrating when you can\'t get a ticket. When thousands of people walk on the same path every day, the thing they came to see is slowly destroyed. Limits also protect the people who live there, since rents and prices rise when every apartment becomes a hotel. What matters is how the limit works. If it\'s only a high price, just the wealthy can go. A lottery, or a set number of cheap tickets, would be a lot fairer.' },
                        { ask: 'Air travel has a large effect on the environment. Should people fly less, and how could that be encouraged?', sample: 'I believe we should, but I don\'t think guilt is a good way to achieve it. People fly because it\'s often cheaper than the train, and that\'s what needs to change. If governments invested in fast night trains and taxed very short flights, many travelers would switch without being told to. Companies have a role as well, because a lot of business trips could easily be video calls. I\'d still make an exception for people visiting family overseas. The goal should be to cut the flights that nobody would really miss.' },
                    ],
                },
            ],
        },
    ],
}
