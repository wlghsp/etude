import type { Section } from './types.js'

// 토플 듣기. 대본과 문제는 모두 새로 쓴 것이다 (docs/specs/spec_toefl.md)
export const listening: Section = {
    key: 'listening',
    title: '듣기',
    tasks: [
        {
            key: 'response',
            title: '알맞은 대답',
            tip: '첫 낱말(Who, When, Why, Would, Did ...)을 놓치지 마세요. 정답이 늘 곧이곧대로 답하지는 않습니다. "모르겠다", "이미 했다"처럼 **돌려 말하는 대답**이 자주 맞습니다. 들린 낱말을 그대로 되풀이하는 보기는 함정일 때가 많습니다.',
            items: [
                {
                    key: 'l-resp-1', title: '한마디 대화 1', kind: 'questions',
                    questions: [
                        { say: 'Do you know when the library closes tonight?', q: 'Choose the best response.', choices: ['I think it\'s open until ten.', 'It\'s next to the science building.', 'Yes, I returned all of them last night.', 'No, it isn\'t very close.'], why: '`when` 을 물었으니 시각이 답입니다. closes 와 소리가 비슷한 close(가까운)는 함정입니다.' },
                        { say: 'Would you mind if I sat here?', q: 'Choose the best response.', choices: ['Not at all. Go right ahead.', 'Yes, I sat over there yesterday.', 'I don\'t mind walking.', 'Sure, I\'ll be there at six.'], why: '`Would you mind` 는 "싫으세요?"라는 뜻이라, 앉아도 좋다면 `Not at all` 로 답합니다.' },
                        { say: 'How did your presentation go this morning?', q: 'Choose the best response.', choices: ['Better than I expected, actually.', 'I went there by bus.', 'It\'s mostly about marine biology.', 'I\'ll present it to you now.'], why: '`How did ... go` 는 어떻게 되었는지를 묻습니다. go 를 "가다"로 들으면 버스 답을 고르게 됩니다.' },
                        { say: 'You haven\'t seen my blue notebook, have you?', q: 'Choose the best response.', choices: ['Did you check under your desk?', 'Yes, blue is my favorite color.', 'I haven\'t read that book.', 'No, I took notes in class.'], why: '되묻는 말로 도와주는 대답입니다. 찾는 물건을 보았는지 물었지 색이나 책 내용을 묻지 않았습니다.' },
                        { say: 'Why don\'t we ask Professor Kim for an extension?', q: 'Choose the best response.', choices: ['It\'s worth a try, I suppose.', 'Because she teaches on Mondays.', 'Her extension is four-two-one.', 'We didn\'t ask her anything.'], why: '`Why don\'t we` 는 까닭을 묻는 말이 아니라 "~하자"는 제안입니다. extension 은 여기서 기한 연장이고, 내선 번호는 함정입니다.' },
                        { say: 'Aren\'t you coming to the game with us?', q: 'Choose the best response.', choices: ['I wish I could, but I have to work.', 'It was a very exciting game to watch.', 'Yes, they came with us.', 'The other team is coming too.'], why: '함께 가지 않느냐는 물음에 못 간다고 까닭을 댑니다. `I wish I could` 는 정중히 거절하는 말입니다.' },
                        { say: 'Who\'s in charge of ordering the lab supplies?', q: 'Choose the best response.', choices: ['That would be Daniel, I believe.', 'There\'s no extra charge for students.', 'They should arrive on Friday.', 'In the cabinet by the door.'], why: '`Who` 를 물었으니 사람입니다. `in charge of` 는 "맡은"이고, 요금(charge)과 다릅니다.' },
                        { say: 'I thought the assignment was due next week.', q: 'Choose the best response.', choices: ['So did I, until I checked the website.', 'Yes, I\'ll be away next week.', 'It was assigned to our group.', 'No, I thought about it very carefully.'], why: '`I thought ...` 는 "~인 줄 알았는데 아니더라"는 말입니다. 나도 그런 줄 알았다가 맞장구가 됩니다.' },
                        { say: 'Should we take the train or drive to the conference?', q: 'Choose the best response.', choices: ['Parking there is a nightmare.', 'Yes, that sounds good to me.', 'The conference lasts for two days.', 'I trained for several weeks.'], why: '주차가 끔찍하다는 말은 기차를 타자는 뜻입니다. 둘 중 하나를 고르라는 물음에 `Yes` 로 답할 수 없습니다.' },
                        { say: 'Can you give me a hand with these boxes?', q: 'Choose the best response.', choices: ['Just let me finish this email.', 'I gave them to you earlier.', 'My hands are quite cold this morning.', 'There are six of them in all.'], why: '이메일만 마치고 돕겠다는 뜻입니다. `give a hand` 는 "도와주다"이고, `Can you give me a hand` 는 도와 달라는 부탁입니다.' },
                    ],
                },
                {
                    key: 'l-resp-2', title: '한마디 대화 2', kind: 'questions',
                    questions: [
                        { say: 'Have you decided which courses you\'re taking next term?', q: 'Choose the best response.', choices: ['I\'m still waiting to talk to my advisor.', 'Yes, the course was extremely difficult.', 'It takes about three months.', 'The term ended last Friday.'], why: '아직 정하지 못했다고 돌려 말합니다. 지난 학기나 걸리는 시간은 묻지 않았습니다.' },
                        { say: 'This coffee machine is broken again.', q: 'Choose the best response.', choices: ['Maybe it\'s time to get a new one.', 'I take mine without sugar.', 'Yes, I had a short break around noon.', 'It makes excellent coffee.'], why: '`again` 에는 지겹다는 마음이 담겨 있습니다. 새로 사자는 말이 자연스럽게 이어집니다.' },
                        { say: 'How long have you been studying Spanish?', q: 'Choose the best response.', choices: ['Since I was in high school.', 'About three times a week.', 'It\'s a two-hour class in the evening.', 'I\'d like to study in Spain.'], why: '`How long have you been` 은 언제부터 이어졌는지 묻습니다. 일주일에 몇 번은 `How often` 의 답입니다.' },
                        { say: 'Didn\'t you say the meeting was in room twelve?', q: 'Choose the best response.', choices: ['They moved it to the main hall.', 'Yes, there were twelve people there.', 'I said I would meet him.', 'It starts at a quarter past.'], why: '내가 그렇게 말하지 않았느냐는 물음에, 장소가 바뀌었다고 알려 줍니다.' },
                        { say: 'Could you turn the music down a little?', q: 'Choose the best response.', choices: ['Oh, sorry. I didn\'t realize it was so loud.', 'I turned left at the corner.', 'Yes, I like this song too.', 'She turned down the offer.'], why: '`turn down` 은 소리를 줄이다입니다. 제안을 거절하다라는 다른 뜻이 함정으로 나왔습니다.' },
                        { say: 'What\'s the new roommate like?', q: 'Choose the best response.', choices: ['Pretty quiet, but friendly.', 'He\'d like the bigger room.', 'I\'d like that very much.', 'He moved in on Sunday.'], why: '`What is ... like?` 는 어떤 사람인지 묻습니다. `like` 를 "좋아하다"나 "원하다"로 들으면 안 됩니다.' },
                        { say: 'I can\'t believe the tickets are already sold out.', q: 'Choose the best response.', choices: ['We should have bought them sooner.', 'I believe they\'re ten dollars.', 'Yes, I sold my old bicycle.', 'The show was better than I thought.'], why: '`should have bought` 는 하지 않은 일을 아쉬워하는 말입니다.' },
                        { say: 'Is anyone using this chair?', q: 'Choose the best response.', choices: ['My friend is just getting a drink.', 'Yes, it\'s much more comfortable now.', 'He\'s the chair of the department.', 'You can use my pen if you like.'], why: '친구 자리라는 뜻을 돌려 말합니다. 학과장(chair)은 소리만 같은 함정입니다.' },
                        { say: 'When are you planning to hand in your report?', q: 'Choose the best response.', choices: ['As soon as I fix the last chart.', 'It\'s about water pollution.', 'I handed him the keys.', 'To Professor Allen\'s office.'], why: '`When` 에 `As soon as ...`(~하자마자)로 답했습니다. 시각을 숫자로 말하지 않아도 때를 말한 것입니다.' },
                        { say: 'You look like you could use a break.', q: 'Choose the best response.', choices: ['I\'ve been at this since six.', 'I didn\'t break anything.', 'No, I don\'t know how to use it.', 'I\'ll look for it right away.'], why: '`could use` 는 "있으면 좋겠다"입니다. 여섯 시부터 붙잡고 있었다는 말은 그렇다는 대답입니다.' },
                    ],
                },
                {
                    key: 'l-resp-3', title: '한마디 대화 3', kind: 'questions',
                    questions: [
                        { say: 'If it rains, are we still going on the field trip?', q: 'Choose the best response.', choices: ['The professor said to bring a coat.', 'It rained a lot last April.', 'Yes, the field was very muddy that day.', 'We went to the art museum.'], why: '겉옷을 가져오라고 했으니 비가 와도 간다는 뜻입니다. 지난 일을 말하는 보기는 앞으로의 일을 물은 것과 맞지 않습니다.' },
                        { say: 'I heard you got the internship.', q: 'Choose the best response.', choices: ['Word travels fast around here.', 'I heard it on the radio.', 'It ships in about a week.', 'You should turn in the form by Friday.'], why: '소문이 참 빠르다는 말로 그렇다고 인정합니다. `internship` 에서 ship 만 들으면 배송 보기를 고르게 됩니다.' },
                        { say: 'Where can I get this form signed?', q: 'Choose the best response.', choices: ['Try the registrar\'s office downstairs.', 'Sign it before the end of May.', 'It\'s a two-page form.', 'I saw the sign on the front door.'], why: '`Where` 를 물었습니다. 언제까지 서명하는지는 다른 물음의 답입니다.' },
                        { say: 'You\'re not going to finish all of that, are you?', q: 'Choose the best response.', choices: ['Help yourself. I\'m already full.', 'I finished it in the library.', 'Yes, we\'re all going together.', 'It ends at half past nine.'], why: '다 먹지 않을 거면 좀 달라는 뜻입니다. `Help yourself` 는 마음껏 드세요입니다.' },
                        { say: 'What made you switch majors?', q: 'Choose the best response.', choices: ['One really good economics class.', 'I made it myself last weekend.', 'The switch is behind the door.', 'I\'m switching to a new phone.'], why: '`What made you ...` 는 무엇 때문에 그랬는지 묻습니다. 좋은 수업 하나 때문이라는 답입니다.' },
                        { say: 'We\'re almost out of printer paper.', q: 'Choose the best response.', choices: ['I\'ll put in an order this afternoon.', 'My paper is almost ten pages.', 'I went out for a few minutes.', 'The printer is on the second floor.'], why: '`out of` 는 다 떨어졌다는 뜻입니다. 주문하겠다는 말이 문제를 풀어 줍니다.' },
                        { say: 'Did the professor go over the exam format?', q: 'Choose the best response.', choices: ['Only briefly, at the very end.', 'She went over there by herself.', 'The exam is over at noon.', 'I did better than last time.'], why: '`go over` 는 훑어 설명하다입니다. 끝에 짧게 했다고 답합니다.' },
                        { say: 'How come you weren\'t at practice yesterday?', q: 'Choose the best response.', choices: ['I had a dentist appointment.', 'I usually come by subway.', 'Practice starts at five.', 'I\'ll come if I have time.'], why: '`How come` 은 `Why` 와 같습니다. 오는 방법(`How`)을 물은 것이 아닙니다.' },
                        { say: 'Do you want to grab lunch before the seminar?', q: 'Choose the best response.', choices: ['Let me see if I can move my one o\'clock.', 'The seminar was quite interesting.', 'I grabbed the wrong jacket.', 'Lunch cost me twelve dollars.'], why: '1시 약속을 옮길 수 있는지 보겠다, 곧 가고 싶다는 뜻입니다. `my one o\'clock` 은 1시에 있는 약속입니다.' },
                        { say: 'That was the last bus, wasn\'t it?', q: 'Choose the best response.', choices: ['I\'m afraid we\'ll have to walk.', 'It lasted almost an hour.', 'Yes, I took the bus last week.', 'The bus stop is on the left.'], why: '걸어가야겠다는 말은 그렇다는 뜻입니다. last 가 "마지막", "이어지다", "지난"으로 다르게 쓰였습니다.' },
                    ],
                },
            ],
        },
        {
            key: 'conversation',
            title: '대화',
            tip: '처음 두 마디에서 **무슨 문제인지**, 마지막 두 마디에서 **무엇을 하기로 했는지** 잡으세요. `Actually`, `but`, `Oh` 뒤에서 이야기가 바뀝니다.',
            items: [
                {
                    key: 'l-conv-1', title: '교재 사기', kind: 'questions', scene: '두 학생이 서점 앞에서 이야기합니다.',
                    audio: [
                        { who: 'A', text: 'Are you buying the chemistry textbook? It\'s ninety dollars.' },
                        { who: 'B', text: 'I was about to, but then I found out the library keeps two copies on reserve.' },
                        { who: 'A', text: 'On reserve? So you can\'t take them home?' },
                        { who: 'B', text: 'Right, two hours at a time. But I live five minutes from the library, so that\'s fine for me.' },
                        { who: 'A', text: 'I have a forty-minute commute. I don\'t think that would work.' },
                        { who: 'B', text: 'Then look for last year\'s edition. Professor Lin said the chapters are the same. Only the problem numbers changed.' },
                        { who: 'A', text: 'Oh, that\'s good to know. I\'ll check the used section first, then.' },
                    ],
                    questions: [
                        { q: 'Why would the library copy not suit the first speaker?', choices: ['The library is far from the speaker\'s home', 'The copy there is last year\'s edition', 'The library charges students a daily fee', 'The library closes before classes end'], why: '40분 걸려 다니는데 책은 두 시간씩 도서관 안에서만 볼 수 있습니다. 옛 판 이야기는 도서관 책이 아니라 중고 책에 관한 것입니다.' },
                        { q: 'What will the student probably do next?', choices: ['Look for a used copy of the older edition', 'Ask Professor Lin to change the problems', 'Borrow the textbook for a two-hour period', 'Buy the new textbook for ninety dollars'], why: '마지막 말 `I\'ll check the used section first` 와 바로 앞의 작년 판 이야기를 합치면 됩니다.' },
                    ],
                },
                {
                    key: 'l-conv-2', title: '조별 과제', kind: 'questions', scene: '같은 조의 두 학생이 이야기합니다.',
                    audio: [
                        { who: 'A', text: 'I looked at the slides last night. There are thirty-two of them.' },
                        { who: 'B', text: 'I know. Everybody added their own section and nobody took anything out.' },
                        { who: 'A', text: 'We only have ten minutes. We\'d have to talk like auctioneers.' },
                        { who: 'B', text: 'What if we cut the history part? The professor covered most of it in class anyway.' },
                        { who: 'A', text: 'That was Kevin\'s section. He worked pretty hard on it.' },
                        { who: 'B', text: 'True. Maybe we could move it to the handout, so it isn\'t wasted.' },
                        { who: 'A', text: 'I like that. Let me message him before we change anything.' },
                    ],
                    questions: [
                        { q: 'What does the speaker mean by "We\'d have to talk like auctioneers"?', choices: ['They would need to speak extremely fast', 'They would need to sell their ideas well', 'They would need to speak in a loud voice', 'They would need to practice many times'], why: '10분에 32장이라는 말 바로 뒤입니다. 경매사는 말이 아주 빠른 것으로 알려져 있습니다. 표현을 몰라도 앞 문장으로 짐작할 수 있습니다.' },
                        { q: 'What do the speakers agree to do first?', choices: ['Contact Kevin about their idea', 'Delete the slides about history', 'Ask the professor for more time', 'Print the handout for the class'], why: '`Let me message him before we change anything` 에서 before 가 차례를 알려 줍니다. 지우거나 옮기는 것은 그다음입니다.' },
                    ],
                },
                {
                    key: 'l-conv-3', title: '기숙사 난방', kind: 'questions', scene: '학생이 기숙사 사무실에 들렀습니다.',
                    audio: [
                        { who: 'A', text: 'Hi, I reported a broken heater on Monday, and it still isn\'t working.' },
                        { who: 'B', text: 'Let me look. Room two-fifteen? It says here that a technician came by on Tuesday, but no one answered.' },
                        { who: 'A', text: 'I was in class all day. I didn\'t get any message about it.' },
                        { who: 'B', text: 'They usually leave a card under the door. Anyway, if you sign this form, they can go in without you.' },
                        { who: 'A', text: 'That\'s fine with me. How soon could they come?' },
                        { who: 'B', text: 'Tomorrow morning at the latest. In the meantime, I can lend you a small electric heater.' },
                        { who: 'A', text: 'That would be a lifesaver. It was freezing in there last night.' },
                    ],
                    questions: [
                        { q: 'Why was the heater not repaired on Tuesday?', choices: ['The student was not in the room', 'The technician went to the wrong room', 'The office lost the student\'s report', 'The technician was missing a part'], why: '기사가 왔지만 아무도 대답하지 않았고, 학생은 온종일 수업에 있었습니다.' },
                        { q: 'What does signing the form allow?', choices: ['Workers to enter while the student is away', 'The student to move to a different room', 'The student to keep the electric heater', 'Workers to leave a card under the door'], why: '`they can go in without you` 를 다르게 쓴 것입니다. 전기난로는 서류와 상관없이 빌려줍니다.' },
                    ],
                },
                {
                    key: 'l-conv-4', title: '지도 교수 면담', kind: 'questions', scene: '학생이 교수의 연구실을 찾았습니다.',
                    audio: [
                        { who: 'A', text: 'Professor, do you have a minute? I\'m stuck on my topic. I want to write about advertising.' },
                        { who: 'B', text: 'That\'s a wonderful subject for a book. You have eight pages.' },
                        { who: 'A', text: 'So, too broad.' },
                        { who: 'B', text: 'A little. Is there one advertisement you keep thinking about?' },
                        { who: 'A', text: 'Actually, yes. There\'s a cereal box from the nineteen fifties that my grandmother kept.' },
                        { who: 'B', text: 'Now that I would like to read about. What does it promise? Who is in the picture, and who isn\'t?' },
                        { who: 'A', text: 'I could compare it with a box from today.' },
                        { who: 'B', text: 'Good. Bring me one paragraph on that by Thursday, and we\'ll see if it holds up.' },
                    ],
                    questions: [
                        { q: 'What does the professor imply by saying "That\'s a wonderful subject for a book"?', choices: ['The topic is too large for the assignment', 'The student should become a professional writer', 'The professor has written a book on the topic', 'The topic has already been studied too often'], why: '칭찬처럼 들리지만 뒤에 `You have eight pages` 가 붙습니다. 학생도 `too broad` 라고 알아듣습니다.' },
                        { q: 'What does the professor ask the student to bring?', choices: ['A paragraph comparing two cereal boxes', 'A cereal box that belonged to a relative', 'An eight-page paper about advertising', 'A list of advertisements from the 1950s'], why: '`one paragraph on that` 에서 that 은 바로 앞의 옛 상자와 오늘 상자의 비교입니다.' },
                    ],
                },
                {
                    key: 'l-conv-5', title: '일정 바꾸기', kind: 'questions', scene: '카페에서 일하는 두 학생이 이야기합니다.',
                    audio: [
                        { who: 'A', text: 'Any chance you could take my Saturday shift? My sister\'s in town.' },
                        { who: 'B', text: 'This Saturday? I would, but I already said yes to Maria for the morning.' },
                        { who: 'A', text: 'Mine\'s in the evening, actually. Five to nine.' },
                        { who: 'B', text: 'Oh. Then I\'d be here practically all day. Could we split it? I\'ll do five to seven.' },
                        { who: 'A', text: 'That would still help a lot. Our dinner is at seven thirty, so I just need to find someone for the rest.' },
                        { who: 'B', text: 'Try Jonas. He was complaining that he didn\'t get enough hours this month.' },
                    ],
                    questions: [
                        { q: 'What does the second speaker offer to do?', choices: ['Work half of the evening shift', 'Trade shifts with Maria instead', 'Work both shifts on Saturday', 'Ask the manager to close early'], why: '5시부터 9시까지 가운데 5시부터 7시까지, 곧 절반을 맡겠다고 했습니다(`split it`).' },
                        { q: 'Why is Jonas mentioned?', choices: ['He would probably like to work more', 'He often complains about his shifts', 'He is having dinner with the sister', 'He is in charge of the work schedule'], why: '근무 시간이 모자라다고 불평했으니 남은 두 시간을 반길 것이라는 뜻입니다. 불평이라는 낱말만 듣고 고르면 틀립니다.' },
                    ],
                },
                {
                    key: 'l-conv-6', title: '잃어버린 파일', kind: 'questions', scene: '두 학생이 컴퓨터실에서 이야기합니다.',
                    audio: [
                        { who: 'A', text: 'Please tell me you know how to get back a deleted file.' },
                        { who: 'B', text: 'Depends. Was it on your laptop or on one of these machines?' },
                        { who: 'A', text: 'This one. I saved it to the desktop yesterday, and today it\'s gone.' },
                        { who: 'B', text: 'Ah. The lab computers erase everything overnight. There\'s a sign about it, but it\'s behind the printer.' },
                        { who: 'A', text: 'Very helpful. That was six pages.' },
                        { who: 'B', text: 'Did you email a draft to anyone? Or print one?' },
                        { who: 'A', text: 'Wait. I sent it to my roommate to proofread. She has everything but the conclusion.' },
                        { who: 'B', text: 'There you go. And next time, save it online.' },
                    ],
                    questions: [
                        { q: 'What does the student mean by saying "Very helpful"?', choices: ['The sign is in a useless place', 'The advice solved the problem', 'The printer has been repaired', 'The sign explained the rule well'], why: '안내문이 프린터 뒤에 있다는 말에 비꼬는 것입니다. 말의 겉뜻과 속뜻이 반대입니다.' },
                        { q: 'What will the student still have to do?', choices: ['Write the ending of the paper again', 'Rewrite all six pages from memory', 'Print a new copy for the roommate', 'Ask the lab staff to recover the file'], why: '`everything but the conclusion` 은 결론만 빼고 모두라는 뜻입니다. 여기서 but 은 except 입니다.' },
                    ],
                },
            ],
        },
        {
            key: 'announcement',
            title: '안내 방송',
            tip: '**무엇이 바뀌었고, 듣는 사람이 무엇을 해야 하는지** 두 가지만 잡으세요. 날짜·장소가 둘 나오면 하나는 바뀌기 전의 것입니다.',
            items: [
                {
                    key: 'l-ann-1', title: '초청 강연', kind: 'questions', scene: '수업을 시작하며 교수가 말합니다.',
                    audio: [{ who: 'A', text: 'Before we begin, a quick announcement. Next Wednesday, we will not meet in this room. Instead, please go to the auditorium in the arts building. Doctor Elena Ruiz, who designed the new city library, will be speaking about how light affects the way people use public spaces. This takes the place of our regular class, so attendance will be taken. After the talk, there will be time for questions. I would like each of you to prepare one in advance and email it to me by Tuesday night.' }],
                    questions: [
                        { q: 'What is the announcement mainly about?', choices: ['A guest talk that replaces a class', 'A tour of the new city library', 'A change in the final exam date', 'A new course on building design'], why: '`takes the place of our regular class` 가 핵심입니다. 도서관은 강연자를 소개하며 나왔습니다.' },
                        { q: 'What must students do by Tuesday night?', choices: ['Send the professor a question', 'Reserve a seat in the auditorium', 'Read an article by Doctor Ruiz', 'Sign the attendance sheet'], why: '`prepare one in advance and email it to me by Tuesday night` 에서 one 은 질문입니다.' },
                    ],
                },
                {
                    key: 'l-ann-2', title: '수영장 공사', kind: 'questions', scene: '학교 체육관의 안내 방송입니다.',
                    audio: [{ who: 'B', text: 'Attention, all swimmers. The main pool will close for repairs this Friday at noon and is expected to reopen in about two weeks. During this time, the small training pool will remain open, but only for scheduled classes. If you swim on your own, you may use the pool at Riverside High School, which has agreed to welcome our members on weekday evenings. Just show your university card at the door. There is no extra cost. Locker rooms here will stay open as usual.' }],
                    questions: [
                        { q: 'Who may use the small training pool during the repairs?', choices: ['Students in scheduled classes', 'Anyone with a university card', 'Members of the high school team', 'People who swim on their own'], why: '`only for scheduled classes`. 혼자 수영하는 사람은 고등학교 수영장으로 가야 합니다.' },
                        { q: 'What is said about the pool at Riverside High School?', choices: ['Members can use it for free on weekday evenings', 'It will be closed for repairs for two weeks', 'It has larger locker rooms than the university', 'Members must register online before visiting'], why: '평일 저녁, 추가 요금 없음(`no extra cost`), 카드만 보이면 됩니다. 2주 공사는 우리 학교 수영장입니다.' },
                    ],
                },
                {
                    key: 'l-ann-3', title: '현장 학습 준비', kind: 'questions', scene: '지질학 수업에서 교수가 말합니다.',
                    audio: [{ who: 'A', text: 'A few reminders about Saturday\'s trip to the canyon. The bus leaves from the north parking lot at seven, not from the main gate as it says on your schedule. The gate is closed on weekends. Bring at least two liters of water, and wear shoes you don\'t mind ruining, because part of the trail follows a stream. You do not need to bring rock hammers. The canyon is a protected area, so we will be taking photographs and notes, and nothing else. If the forecast calls for thunderstorms, I will email everyone by six that morning.' }],
                    questions: [
                        { q: 'What mistake does the professor correct?', choices: ['The place where the bus will leave', 'The time when the bus will leave', 'The amount of water that is needed', 'The day on which the trip will be held'], why: '일정표에는 정문이라고 적혀 있지만 북쪽 주차장입니다. 시각(7시)이 바뀌었다는 말은 없습니다.' },
                        { q: 'Why should students leave their rock hammers at home?', choices: ['Taking samples is not allowed there', 'The hammers are too heavy to carry', 'The professor will provide the tools', 'The rocks are dangerous when wet'], why: '`protected area`(보호 구역)라 사진과 기록만 남깁니다. 돌을 가져올 수 없다는 뜻입니다.' },
                        { q: 'What will the professor do if storms are expected?', choices: ['Contact students early on Saturday', 'Move the class to the north building', 'Wait for the students at the gate', 'Cancel the bus on Friday evening'], why: '`by six that morning` 에서 that morning 은 떠나는 토요일 아침입니다.' },
                    ],
                },
                {
                    key: 'l-ann-4', title: '장학금 설명회', kind: 'questions', scene: '학생 라운지의 안내입니다.',
                    audio: [{ who: 'B', text: 'If you are thinking about studying abroad next year, listen up. The deadline for the Global Scholars award has been moved forward by two weeks, to October fifteenth. Every year, strong applicants miss out for the same reason: they ask for recommendation letters too late. So talk to your professors this week. If you are not sure how to write your personal statement, drop by our workshop on Thursday at four, in the student center. You don\'t have to sign up, but do bring a draft, even a rough one.' }],
                    questions: [
                        { q: 'What does the speaker say about the deadline?', choices: ['It is earlier than it was before', 'It has been extended by two weeks', 'It is the same as it was last year', 'It will be announced on Thursday'], why: '`moved forward` 는 앞당겨졌다는 뜻입니다. 늘어났다고 듣기 쉬운 표현입니다.' },
                        { q: 'What common mistake does the speaker mention?', choices: ['Waiting too long to request letters', 'Writing a statement that is too rough', 'Forgetting to sign up for the workshop', 'Applying to too many programs at once'], why: '`they ask for recommendation letters too late`. 거친 초안은 가져와도 된다고 했습니다.' },
                    ],
                },
                {
                    key: 'l-ann-5', title: '실험실 안전', kind: 'questions', scene: '화학 실험 조교가 말합니다.',
                    audio: [{ who: 'A', text: 'Good afternoon, everyone. Starting today, there is a new procedure for broken glass. Until now, you have been putting it in the regular trash, and last week one of the cleaning staff was cut. From now on, all broken glass goes in the blue box next to the sink. Please don\'t pick it up with your hands, even with gloves on. Use the brush and pan on the wall. And if you do get hurt, no matter how small the cut is, tell me before you leave.' }],
                    questions: [
                        { q: 'Why was the procedure changed?', choices: ['A worker was injured by broken glass', 'A student forgot to wear lab gloves', 'The regular trash was filling up fast', 'The blue box had been placed too high'], why: '지난주에 청소하는 분이 베였습니다.' },
                        { q: 'How should students pick up broken glass?', choices: ['With a brush and pan', 'With a pair of gloves', 'With a wet paper towel', 'With help from the staff'], why: '`even with gloves on` 이라고 했으니 장갑을 껴도 손으로는 안 됩니다. 들은 낱말이지만 하지 말라는 쪽입니다.' },
                    ],
                },
            ],
        },
        {
            key: 'talk',
            title: '강의',
            tip: '첫 두 문장에서 주제를, `but`, `however`, `so` 뒤에서 요지를 잡으세요. 예가 나오면 **무엇의 예인지**를 함께 적습니다. 메모는 낱말 몇 개면 됩니다. 문장으로 쓰면 다음 말을 놓칩니다.',
            items: [
                {
                    key: 'l-talk-1', title: '심리학: 고르기의 피로', kind: 'questions', scene: '심리학 강의의 일부입니다.',
                    audio: [{ who: 'A', text: 'Most of us assume that having more options is always better. But think about the last time you tried to pick a movie to watch at home. Did you spend twenty minutes scrolling and then give up? Psychologists call this choice overload. In one well-known study, a store set up a table with samples of jam. On some days there were twenty-four kinds, and on other days only six. The big table attracted more people. But here is the interesting part. People who stopped at the small table were far more likely to actually buy a jar. Now, I should add that later studies have not always found the same result. When people already know what they like, a long list doesn\'t bother them at all. A coffee expert is happy to see forty kinds of beans. So the problem is not simply the number of options. It is having many options and no clear way to compare them. That is why good websites give you filters. They don\'t remove choices. They give you a way to ignore most of them.' }],
                    questions: [
                        { q: 'What is the talk mainly about?', choices: ['Why too many options can make choosing difficult', 'How stores decide which products to give away', 'Why people prefer to watch movies in their homes', 'How websites collect information on customers'], why: '영화·잼·웹사이트는 모두 "고를 것이 많을 때"의 예입니다.' },
                        { q: 'What did the study with jam find?', choices: ['The smaller display led more people to buy', 'The larger display was ignored by shoppers', 'The number of kinds had no effect on sales', 'Shoppers disliked most of the free samples'], why: '큰 상은 사람을 더 모았지만, 산 비율은 작은 상이 훨씬 높았습니다.' },
                        { q: 'Why does the speaker mention a coffee expert?', choices: ['To show that knowledge makes many options easier', 'To prove that coffee is more popular than jam', 'To explain why stores hire people with training', 'To describe someone who dislikes long lists'], why: '이미 좋아하는 것을 아는 사람은 긴 목록이 괴롭지 않다는 말의 예입니다.' },
                        { q: 'According to the speaker, what do filters on websites do?', choices: ['They help people leave out most of the options', 'They reduce the number of products for sale', 'They recommend the products experts prefer', 'They prevent people from comparing prices'], why: '`They don\'t remove choices. They give you a way to ignore most of them.` 상품 수가 줄어드는 것이 아닙니다.' },
                    ],
                },
                {
                    key: 'l-talk-2', title: '생물: 겨울을 나는 개구리', kind: 'questions', scene: '생물학 팟캐스트의 일부입니다.',
                    audio: [{ who: 'B', text: 'Today I want to talk about an animal that survives winter by freezing. I mean that literally. The wood frog lives as far north as Alaska. When the temperature drops, it doesn\'t dig deep into the ground or swim to the bottom of a lake. It just sits under some leaves and turns to ice. Its heart stops. It stops breathing. If you picked one up, it would feel like a stone. So why doesn\'t it die? The danger in freezing is that ice crystals form inside the cells and tear them apart. The frog avoids this with sugar. As ice begins to form on its skin, its liver releases huge amounts of glucose into the blood. The sugar is carried into the cells and keeps the water there from freezing. Ice does form, but only in the spaces between the cells. In spring, the frog melts from the inside out, and within a day it\'s hopping around. Doctors are very interested in this. At the moment, a human heart for transplant can be kept outside the body for only a few hours. If we could freeze organs safely, the way this frog does, that could change everything.' }],
                    questions: [
                        { q: 'What is the main topic of the talk?', choices: ['How an animal survives being frozen', 'Why some frogs move north in winter', 'How doctors keep human hearts healthy', 'Why sugar is harmful to living cells'], why: '숲개구리가 얼고도 사는 방법이 주제이고, 장기 이식은 그 쓸모를 말하는 끝부분입니다.' },
                        { q: 'What role does sugar play in the frog\'s body?', choices: ['It keeps the inside of the cells from freezing', 'It gives the frog enough energy to dig a hole', 'It makes the frog\'s heart beat more quickly', 'It melts the ice between the cells in spring'], why: '포도당이 세포 안의 물이 얼지 않게 합니다. 얼음은 세포 **사이**에만 생깁니다.' },
                        { q: 'What does the speaker say about the frog in winter?', choices: ['Its heart and breathing stop completely', 'It sleeps at the bottom of a deep lake', 'It wakes up every few days to eat leaves', 'It stays warm by hiding under the ground'], why: '호수 바닥이나 땅속으로 가지 **않는다**고 했습니다. 부정문에 나온 낱말이 틀린 보기로 나왔습니다.' },
                        { q: 'Why does the speaker mention heart transplants?', choices: ['To point out a possible use of this research', 'To give an example of a dangerous operation', 'To compare the hearts of frogs and humans', 'To explain why frogs are used in hospitals'], why: '장기를 안전하게 얼릴 수 있다면 모든 것이 바뀔 것이라고 했습니다. 연구가 어디에 쓰일지 말한 것입니다.' },
                    ],
                },
                {
                    key: 'l-talk-3', title: '역사: 표준시가 생긴 날', kind: 'questions', scene: '역사 강의의 일부입니다.',
                    audio: [{ who: 'A', text: 'If I asked you what time it is, you would look at your phone, and everyone in this room would give me the same answer. In the early eighteen hundreds, that wasn\'t true. Each town set its clocks by the sun. Noon was simply when the sun was highest, so when it was noon in one city, it might be ten minutes past noon in a city to the east. And honestly, nobody cared. If a journey takes two days by horse, ten minutes means nothing. What changed everything was the railroad. Suddenly people were moving fast enough for those minutes to matter. Imagine two trains sharing one track, and each driver is using a different clock. That is not just inconvenient. It\'s deadly. So in eighteen eighty-three, railroad companies in North America divided the continent into zones and agreed on a single time within each one. Notice who made that decision. It wasn\'t the government. In fact, the United States did not make these zones law until nineteen eighteen. For thirty-five years, the country ran on time that had been invented by private companies, simply because it worked.' }],
                    questions: [
                        { q: 'What is the talk mainly about?', choices: ['How shared time zones came to be used', 'Why early railroads were often dangerous', 'How people measured time using the sun', 'Why governments took over the railroads'], why: '해로 정하던 시각 → 철도 → 시간대 → 법의 차례로, 표준 시간대가 생긴 이야기입니다.' },
                        { q: 'Why did time differences between towns not matter at first?', choices: ['Travel was too slow for minutes to be important', 'Most people did not own a clock or a watch', 'Towns were built very close to one another', 'The sun was a more accurate guide than clocks'], why: '`If a journey takes two days by horse, ten minutes means nothing` 이 근거입니다.' },
                        { q: 'Why does the speaker mention two trains on one track?', choices: ['To show why using different clocks was a danger', 'To explain why railroads built additional tracks', 'To describe an accident that happened in 1883', 'To argue that train drivers needed more training'], why: '서로 다른 시계를 쓰면 부딪힐 수 있다는 가정(`Imagine`)입니다. 실제로 있었던 사고를 말한 것이 아닙니다.' },
                        { q: 'What does the speaker find notable about the 1883 decision?', choices: ['It was made by companies, not by the government', 'It was accepted only after thirty-five years', 'It was copied from a system used in Europe', 'It was opposed by most of the railroad workers'], why: '`Notice who made that decision. It wasn\'t the government.` 35년은 법이 될 때까지 걸린 시간이고, 그동안에도 널리 쓰였습니다.' },
                    ],
                },
                {
                    key: 'l-talk-4', title: '예술: 고친 자리를 드러내기', kind: 'questions', scene: '미술 강의의 일부입니다.',
                    audio: [{ who: 'B', text: 'When a museum repairs a broken vase, visitors often expect the damage to disappear. For a long time, that was the goal. A skilled restorer would fill the cracks, match the paint, and leave no sign of the work. Today, most conservators would say that is a kind of lie. If you can\'t tell which parts are original, you may end up admiring something that was painted last year. So there is a rule many of them follow, sometimes called the six-foot, six-inch rule. From six feet away, the repair should not catch your eye, so you can enjoy the object as a whole. But from six inches away, you should be able to see exactly what was added. There\'s a second rule, and I think it\'s even more important. Whatever you do should be reversible. Use glue that can be dissolved. Use paint that can be removed. Why? Because the restorers of the past were also sure that they were right. Some of them used strong cement on ancient statues, and it did more harm than the original break. A good conservator assumes that someone, someday, will know better.' }],
                    questions: [
                        { q: 'What is the speaker\'s main point?', choices: ['Modern repairs should be visible and removable', 'Museums should never repair damaged objects', 'Ancient artists used better glue than we do', 'Visitors prefer objects with visible cracks'], why: '두 규칙(가까이 보면 보이게, 되돌릴 수 있게)이 강의의 뼈대입니다.' },
                        { q: 'According to the six-foot, six-inch rule, what should a viewer notice?', choices: ['The repair only when standing very close', 'The repair only when standing far away', 'The size of the object before the repair', 'The name of the person who repaired it'], why: '6피트(약 1.8m)에서는 눈에 띄지 않고, 6인치(약 15cm)에서는 보여야 합니다.' },
                        { q: 'Why does the speaker mention cement?', choices: ['To give an example of a harmful past repair', 'To name a material that is easy to dissolve', 'To explain how ancient statues were built', 'To recommend a strong material for statues'], why: '옛 복원가들도 옳다고 믿었지만 오히려 해를 끼친 예입니다. 그래서 되돌릴 수 있어야 합니다.' },
                        { q: 'What does the speaker imply at the end?', choices: ['Future experts may improve on today\'s methods', 'Conservators today make very few mistakes', 'Old statues will soon be impossible to save', 'Museums should hire more experienced staff'], why: '`someone, someday, will know better` 는 언젠가 더 잘 아는 사람이 나온다는 뜻입니다. 지금의 방법도 틀릴 수 있다는 겸손입니다.' },
                    ],
                },
                {
                    key: 'l-talk-5', title: '경제: 줄이 길어지는 까닭', kind: 'questions', scene: '경영학 강의의 일부입니다.',
                    audio: [{ who: 'A', text: 'Let\'s talk about something you all hate: waiting in line. Suppose a coffee shop has one worker who can serve sixty customers an hour, and about forty-five customers arrive every hour. On paper, there should be no problem. The worker has time to spare. So why is there still a line? The answer is variation. Customers don\'t arrive one per minute like parts in a factory. Five come in together, and then nobody comes for a while. The worker can\'t save up those empty minutes and use them later. Once they\'re gone, they\'re gone. And the busier the worker is, the worse this gets. Going from fifty percent busy to sixty percent adds only a little to the wait. But going from eighty-five to ninety-five percent can make it several times longer. Managers often get this wrong. They see a worker standing still and think, that\'s waste. They cut the staff until everyone is busy all the time, and then they wonder why customers are leaving. So a little idle time is not waste. It\'s the price of a short line.' }],
                    questions: [
                        { q: 'What is the talk mainly about?', choices: ['Why lines form even when workers have enough time', 'How coffee shops can attract many more customers', 'Why factory work is more regular than other work', 'How managers should train their newest employees'], why: '첫 물음 `So why is there still a line?` 에 답하는 강의입니다.' },
                        { q: 'What does the speaker mean by "variation"?', choices: ['Customers arrive at irregular times', 'Customers order many kinds of drinks', 'Workers serve people at the same speed', 'Shops open at different times each day'], why: '다섯 명이 한꺼번에 오고 한동안 아무도 오지 않는다는 설명이 바로 이어집니다.' },
                        { q: 'What happens when a worker goes from 85 to 95 percent busy?', choices: ['Waiting times become much longer', 'Waiting times stay almost the same', 'The shop begins to save more money', 'Customers begin to arrive together'], why: '조금만 느는 것은 50에서 60으로 갈 때입니다. 숫자 두 쌍을 나눠 들어야 합니다.' },
                        { q: 'What is the speaker\'s opinion of idle time?', choices: ['A small amount of it is useful', 'It is a sign of poor management', 'It should be used for cleaning', 'It can be saved for busy hours'], why: '`It\'s the price of a short line` 은 짧은 줄을 위해 치를 만한 값이라는 뜻입니다. 빈 시간을 모아 둘 수 없다고도 했습니다.' },
                    ],
                },
                {
                    key: 'l-talk-6', title: '언어학: 이름이 없는 색', kind: 'questions', scene: '언어학 강의의 일부입니다. (조금 어려움)',
                    audio: [{ who: 'B', text: 'Here is a question that has kept linguists busy for more than a century. Does the language you speak shape what you are able to see? Take color. Russian has no single word for blue. It has one word for light blue and another for dark blue, and speakers treat them as separate colors, much the way English speakers treat red and pink. So do Russians see blue differently? In one experiment, volunteers were shown three blue squares and asked which two matched. Russian speakers were slightly faster when the squares fell on opposite sides of their light and dark boundary. English speakers showed no such advantage. Now, before you run off and tell your friends that language controls the mind, look at the size of the effect. We are talking about a fraction of a second. And when the Russian speakers were asked to repeat numbers silently during the task, which kept the language part of the brain occupied, the advantage vanished. That tells us something important. Their eyes were not different. Rather, the words were quietly helping them sort what they saw. So I would put it this way: language is less like a pair of glasses you can never take off, and more like a helpful assistant who whispers suggestions.' }],
                    questions: [
                        { q: 'What is the talk mainly about?', choices: ['Whether language influences the way people perceive color', 'Why Russian has a larger number of color words than English', 'How children learn the names of colors in two languages', 'Whether some people are unable to see the color blue'], why: '첫 물음 `Does the language you speak shape what you are able to see?` 에 색을 예로 들어 답합니다.' },
                        { q: 'Why does the speaker mention red and pink?', choices: ['To help listeners understand how Russians treat two blues', 'To identify two colors that Russian speakers often confuse', 'To describe the squares that were used in the experiment', 'To show that English has more color words than Russian'], why: '영어에서 red 와 pink 를 다른 색으로 여기듯, 러시아어에서는 두 파랑이 다른 색이라는 비유입니다.' },
                        { q: 'What happened when Russian speakers repeated numbers silently?', choices: ['They lost their advantage in the task', 'They became even faster at matching', 'They began to confuse the two blues', 'They refused to finish the experiment'], why: '`the advantage vanished`. 언어를 맡은 부분이 바빠지자 도움이 사라졌으니, 눈이 아니라 낱말이 돕고 있었던 것입니다.' },
                        { q: 'What does the speaker mean by comparing language to an assistant?', choices: ['It offers help but does not determine what we see', 'It must be trained before it becomes really useful', 'It works better in some languages than in others', 'It permanently changes the way that our eyes work'], why: '벗을 수 없는 안경이 아니라 제안을 속삭이는 조수. 영향은 있지만 지배하지는 않는다는 뜻입니다. `less like A, more like B` 를 들으세요.' },
                    ],
                },
            ],
        },
    ],
}
