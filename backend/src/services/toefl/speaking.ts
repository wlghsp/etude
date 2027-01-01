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
                {
                    key: 's-rep-5', title: '체육관 안내', kind: 'repeat', scene: '학교 체육관에 처음 등록했습니다. 직원의 말을 그대로 따라 하세요.',
                    sentences: [
                        'Scan your card at the gate.',
                        'The pool is closed on Mondays.',
                        'Please wipe down each machine after you use it.',
                        'You can rent a locker for a whole semester at the desk.',
                        'If you have never lifted weights before, ask one of us to show you how.',
                        'Classes fill up quickly, so it is a good idea to sign up a few days ahead.',
                        'Anyone who misses three classes without canceling will lose the right to book for the rest of the month.',
                    ],
                },
                {
                    key: 's-rep-6', title: '요리 수업', kind: 'repeat', scene: '요리 수업의 첫날입니다. 강사의 말을 그대로 따라 하세요.',
                    sentences: [
                        'Wash your hands before we start.',
                        'Keep your fingers away from the blade.',
                        'Let the pan get hot before you add the oil.',
                        'The onions are ready when they turn soft and golden.',
                        'Taste the soup as you go, because you cannot take the salt out later.',
                        'While the bread is in the oven, we will clean up and set the table together.',
                        'Once you understand why each step matters, you will be able to cook without looking at a recipe.',
                    ],
                },
                {
                    key: 's-rep-7', title: '라디오 방송국 견학', kind: 'repeat', scene: '학교 라디오 방송국을 둘러봅니다. 진행자의 말을 그대로 따라 하세요.',
                    sentences: [
                        'This is where we record.',
                        'Stay quiet when the red light is on.',
                        'We broadcast live from six until ten.',
                        'Most of our hosts had no experience when they joined.',
                        'The hardest part is learning to sound natural while reading from a script.',
                        'Listeners can tell right away when you are not interested in what you are saying.',
                        'If you have an idea for a show, write it on one page and leave it in the box beside the door.',
                    ],
                },
                {
                    key: 's-rep-8', title: '동물 보호소', kind: 'repeat', scene: '동물 보호소에서 봉사를 시작합니다. 담당자의 말을 그대로 따라 하세요.',
                    sentences: [
                        'The dogs eat at seven.',
                        'Always close both gates behind you.',
                        'Let the cats come to you first.',
                        'Some of these animals have never lived in a house.',
                        'Write down anything unusual, even if it seems unimportant at the time.',
                        'We ask every family to visit twice before they take an animal home with them.',
                        'It may take several weeks for a frightened dog to trust you, so please do not take it personally.',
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
                {
                    key: 's-int-5', title: '음식과 요리', kind: 'interview', scene: '사람들의 식습관을 알아보는 연구에 참여합니다. 진행자의 질문에 답하세요.',
                    questions: [
                        { ask: 'Thanks for joining us today. To start, could you tell me what you usually eat on a normal weekday?', sample: 'On a normal weekday I keep things pretty simple. I have coffee and a banana in the morning, because I\'m never really hungry before nine. Lunch is usually whatever the cafeteria is serving, so it\'s often rice with some kind of soup. Dinner is the one meal I actually think about. I try to cook something with vegetables at least three nights a week, and on the other nights, to be honest, I eat leftovers standing up in the kitchen.' },
                        { ask: 'Do you enjoy cooking, or do you see it more as something you have to do?', sample: 'It depends on who I\'m cooking for. When it\'s only me, it feels like a chore, and I\'ll make the fastest thing I can. But when friends come over, I really enjoy it. I like planning the menu, and I like the noise of everybody talking while something is on the stove. Last month I spent an entire afternoon making dumplings with my roommate. They looked terrible, but we laughed the whole time. So I guess what I enjoy isn\'t the cooking itself. It\'s the company.' },
                        { ask: 'Some people say that families eat together less often than they used to. Do you think that is a problem?', sample: 'I think it is, although I understand why it happens. Parents work late, and children have activities in the evening. The trouble is that dinner used to be the one time when everyone heard about each other\'s day, and nothing has really replaced it. In my family we missed each other all week, so my mother made Sunday breakfast a rule. Nobody was allowed to skip it. That taught me that it doesn\'t have to be every night. What counts is having one regular meal that people protect.' },
                        { ask: 'Should schools teach all children how to cook? Why or why not?', sample: 'Yes, I\'d strongly support that. Cooking is one of the few skills that every single person will use, yet many students leave school without being able to make a basic meal. As a result, they depend on fast food, which costs more and isn\'t very healthy. Cooking also brings other subjects to life. You use math when you change the size of a recipe, and chemistry when bread rises. Schools would need kitchens and extra staff, of course, but even ten lessons a year would make a real difference.' },
                    ],
                },
                {
                    key: 's-int-6', title: '기술과 소통', kind: 'interview', scene: '사람들이 연락하는 방식에 관한 설문에 참여합니다. 진행자의 질문에 답하세요.',
                    questions: [
                        { ask: 'Hello, and thank you for your time. First, how do you usually keep in touch with your friends and family?', sample: 'Mostly by text message. I have a group chat with my family, and my father sends a photo of our dog to it nearly every morning. With close friends, I prefer voice messages, because I can hear whether they\'re joking or actually upset. I only call when something is important or complicated. And my grandmother is the exception. She doesn\'t like screens at all, so I phone her every Sunday evening, and those calls are probably the best conversations I have all week.' },
                        { ask: 'Have you ever had a misunderstanding because of a text message? What happened?', sample: 'Yes, and it was pretty silly. A friend asked if I wanted to go camping, and I answered with just one word, "fine." I meant that it sounded good. She thought I was annoyed, so she quietly invited someone else. I didn\'t find out until the weekend, when I had already packed my bag. We laughed about it later, but it changed the way I write. Now, if a message could be read in two ways, I either add a few more words or simply pick up the phone.' },
                        { ask: 'Some people take regular breaks from their phones and social media. Do you think this is a good idea?', sample: 'I think it can be, as long as people are realistic about it. I tried giving up social media for a month, and the first week was surprisingly hard. I kept reaching for my phone without any reason, which showed me how automatic the habit had become. After that, I slept better and read two books. But as soon as the month ended, I went right back. So a short break is useful for noticing the problem, but small daily rules, like no phone in the bedroom, work better for solving it.' },
                        { ask: 'Do you believe technology has made people closer to each other or more distant? Please explain.', sample: 'I\'d say it has made distant people closer and close people a little more distant. Thirty years ago, a friend who moved abroad would slowly disappear from your life. Now I can see my cousin\'s baby learning to walk in real time, and that\'s wonderful. On the other hand, I\'ve sat at dinners where four people were all looking at four different screens. I don\'t blame the technology itself for that. It gives us a way out of every boring moment, and we have to decide not to take it.' },
                    ],
                },
                {
                    key: 's-int-7', title: '돈과 소비', kind: 'interview', scene: '대학생과 직장인의 소비 습관을 조사합니다. 진행자의 질문에 답하세요.',
                    questions: [
                        { ask: 'Hi, and welcome. Let\'s start with something simple. What was the last thing you bought that you were really happy with?', sample: 'That would be a second-hand backpack I found about two months ago. My old one had a broken zipper, and I\'d been looking at new ones, but they were all over a hundred dollars. Then I saw this one at a flea market for fifteen. It\'s dark green, it has a pocket in exactly the right place for my water bottle, and somebody had already sewn up a small hole very neatly. I like that it has a history. I use it every single day.' },
                        { ask: 'Would you say you are careful with money? How do you decide whether to buy something?', sample: 'I\'m fairly careful, mainly because I wasn\'t always. In my first year of college I spent a whole month\'s budget in ten days. Since then I\'ve followed a simple rule. If something costs more than fifty dollars, I wait a week before buying it. About half the time I forget that I even wanted it, which tells me everything I need to know. The other half of the time I buy it without feeling guilty. I\'m less strict about books and train tickets, because I rarely regret those.' },
                        { ask: 'Many people today rent or share things such as cars, tools, or even clothes. What do you think of this trend?', sample: 'On the whole, I think it\'s a positive trend. Most people use a drill for maybe ten minutes a year, so it makes no sense for every apartment to have one. Sharing saves money and space, and it means fewer things are produced and thrown away. There is a downside, though. When nobody owns something, nobody takes very good care of it. The shared bikes in my city are often broken. So it works best in small groups, such as one building, where you know who used the thing before you.' },
                        { ask: 'Should schools be responsible for teaching young people how to manage money, or is that a job for parents?', sample: 'I think schools should take the lead, because parents don\'t all start from the same place. If your family has always struggled with debt, you can\'t easily learn at home how to avoid it. A basic course on budgets, loans, and interest would give everyone the same starting point. That said, parents still teach something a class can\'t, which is attitude. Children notice whether their parents save, argue about bills, or buy things to feel better. So schools should explain how money works, while families show how to live with it.' },
                    ],
                },
                {
                    key: 's-int-8', title: '예술과 여가', kind: 'interview', scene: '시의 문화 행사에 관한 의견을 모읍니다. 진행자의 질문에 답하세요.',
                    questions: [
                        { ask: 'Good afternoon. I\'d like to begin with your free time. What kind of music, film, or art do you enjoy the most?', sample: 'I\'d have to say film, and especially documentaries. I like stories about ordinary people who do one thing extremely well. Not long ago I watched one about a man who repairs old clocks, and I expected to be bored after ten minutes. Instead, I stayed up until one in the morning to finish it. I enjoy music as well, but I usually have it on in the background, while a good film makes me put everything else down. That doesn\'t happen to me very often these days.' },
                        { ask: 'Can you describe a cultural event, such as a concert or an exhibition, that made an impression on you?', sample: 'A few years ago I went to a concert that was held in an empty swimming pool. An old public pool had been closed, and before it was torn down, a string quartet played there for one night. We sat on the floor of the deep end. The sound was strange and beautiful, because every note seemed to stay in the air. What I remember most is that people who had learned to swim there as children were crying. It was a concert, but it was also a way of saying goodbye.' },
                        { ask: 'Do you think people get more out of an event when they attend it in person rather than watching it online?', sample: 'In most cases, yes. When you\'re there in person, you give it your full attention, partly because you\'ve made the effort to get there. At home, I pause the video, check my messages, and never come back. There\'s also the crowd. Laughing in a full theater is a completely different feeling from laughing alone on your sofa. Even so, I wouldn\'t want the online version to disappear. For someone who lives far away or can\'t easily leave the house, it isn\'t a poor copy. It\'s the only chance they have.' },
                        { ask: 'Our city has a limited budget. Should it pay for cultural events, or should that money go to more practical needs?', sample: 'I\'d argue that it should do both, but in a smart way. Roads and clinics have to come first, and nobody would deny that. However, culture isn\'t just decoration. A free festival brings customers to local shops and gets neighbors to talk to each other, and both of those have practical value. What I\'d avoid is spending a huge sum on one famous performer. I\'d rather see the same money divided into small grants for schools, local musicians, and libraries. That way, more people would take part, and the effect would last longer.' },
                    ],
                },
            ],
        },
    ],
}
