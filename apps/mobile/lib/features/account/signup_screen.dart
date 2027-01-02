import 'package:material_ui/material_ui.dart';

import '../../core/theme.dart';
import '../../core/widgets.dart';
import '../../services/stores.dart';
import 'login_view.dart';

class SignupScreen extends StatefulWidget {
  const SignupScreen({super.key, required this.store});

  final AccountStore store;

  @override
  State<SignupScreen> createState() => _SignupScreenState();
}

class _SignupScreenState extends State<SignupScreen> {
  final _form = GlobalKey<FormState>();
  final _username = TextEditingController();
  final _password = TextEditingController();
  final _confirm = TextEditingController();
  final _name = TextEditingController();
  final _email = TextEditingController();
  String? _error;
  bool _busy = false;

  @override
  void dispose() {
    for (final field in [_username, _password, _confirm, _name, _email]) {
      field.dispose();
    }
    super.dispose();
  }

  Future<void> _submit() async {
    if (_busy || !_form.currentState!.validate()) return;
    setState(() => _busy = true);
    final error = await widget.store.signup({
      'username': _username.text,
      'password': _password.text,
      'name': _name.text,
      'email': _email.text,
    });
    if (!mounted) return;
    if (error == null) return Navigator.pop(context);
    setState(() {
      _error = error;
      _busy = false;
    });
  }

  static final _usernameRule = RegExp(r'^[A-Za-z0-9_]{4,20}$');

  @override
  Widget build(BuildContext context) => AuthPage(
    title: '회원가입',
    formKey: _form,
    children: [
      LabeledField(
        label: '아이디',
        controller: _username,
        hint: '영문, 숫자, 밑줄(_)로 4~20자',
        autofill: AutofillHints.newUsername,
        keyboard: TextInputType.visiblePassword,
        validator: (value) => _usernameRule.hasMatch(value.trim()) ? null : '영문, 숫자, 밑줄(_)로 4~20자',
      ),
      NewPasswordFields(label: '비밀번호', password: _password, confirm: _confirm),
      LabeledField(label: '이름', controller: _name, autofill: AutofillHints.name, maxLength: 50),
      LabeledField(
        label: '이메일',
        controller: _email,
        autofill: AutofillHints.email,
        keyboard: TextInputType.emailAddress,
        maxLength: 254,
        validator: (value) => emailRule.hasMatch(value.trim()) ? null : '이메일 주소를 다시 확인해 주세요.',
        onSubmitted: _submit,
      ),
      if (_error != null) FormError(_error!),
      FilledButton(onPressed: _busy ? null : _submit, child: const Text('가입하기')),
      const SizedBox(height: 16),
      const KoText(
        '쓴 답은 채점을 위해 Google AI로 보내져요. 답에 개인정보는 쓰지 마세요.',
        textAlign: TextAlign.center,
        style: noteStyle,
      ),
      if (hasRecords(widget.store.data)) ...[
        const SizedBox(height: 16),
        const KoText('이 휴대폰에서 학습한 기록이 새 계정에 이어져요.', textAlign: TextAlign.center, style: noteStyle),
      ],
    ],
  );
}
